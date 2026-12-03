import json
from typing import Optional
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.database.repository import (
    append_interaction,
    get_session_detail,
    list_sessions,
    replace_session_steps,
    save_analysis_session,
    update_learner_state,
)
from app.schemas.analysis import AnalysisResult, ConfirmStepsRequest
from app.schemas.demo import DemoScenarioDetail, DemoScenarioSummary, DemoStartRequest
from app.schemas.session import SessionDetail, SessionsListResponse
from app.schemas.tutor import (
    LearnerState,
    ReattemptRequest,
    ReflectionRequest,
    RevealSolutionRequest,
    TutorActionResponse,
    TutorHintRequest,
    TutorRespondRequest,
)
from app.services.demo_service import (
    build_demo_analysis,
    get_demo_scenario_detail,
    list_demo_scenarios,
)
from app.services.diagnosis_service import AnalysisInputError, analyze_student_work
from app.services.image_processor import (
    ImageValidationError,
    ProcessedImage,
    validate_and_preprocess_image,
)
from app.services.tutor_service import (
    evaluate_final_reflection,
    evaluate_step_reattempt,
    evaluate_student_response,
    request_next_hint,
    unlock_full_solution,
)

router = APIRouter(prefix="/api")


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "ThinkBack AI Backend",
        "ai_configured": settings.ai_configured,
        "gemini_model": settings.gemini_model,
        "demo_mode_ready": True,
        "sympy_ready": True,
    }


@router.post("/analyze", response_model=AnalysisResult)
async def analyze_attempt(
    question_image: Optional[UploadFile] = File(default=None),
    attempt_image: Optional[UploadFile] = File(default=None),
    question_text: Optional[str] = Form(default=None),
    attempt_steps: Optional[str] = Form(default=None),
    student_explanation: Optional[str] = Form(default=None),
) -> AnalysisResult:
    processed_q_img: Optional[ProcessedImage] = None
    processed_a_img: Optional[ProcessedImage] = None

    try:
        if question_image is not None and question_image.filename:
            raw_q = await question_image.read()
            processed_q_img = validate_and_preprocess_image(
                raw_q,
                content_type=question_image.content_type,
                filename=question_image.filename,
                enhance_for_ocr=False,
            )

        if attempt_image is not None and attempt_image.filename:
            raw_a = await attempt_image.read()
            processed_a_img = validate_and_preprocess_image(
                raw_a,
                content_type=attempt_image.content_type,
                filename=attempt_image.filename,
                enhance_for_ocr=True,
            )
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed_steps: list[str] = []
    if attempt_steps and attempt_steps.strip():
        stripped = attempt_steps.strip()
        if stripped.startswith("["):
            try:
                loaded = json.loads(stripped)
                if isinstance(loaded, list):
                    parsed_steps = [str(item).strip() for item in loaded if str(item).strip()]
            except json.JSONDecodeError:
                parsed_steps = [line.strip() for line in stripped.splitlines() if line.strip()]
        else:
            parsed_steps = [line.strip() for line in stripped.splitlines() if line.strip()]

    try:
        analysis, learner_state = analyze_student_work(
            question_text=question_text,
            manual_steps=parsed_steps or None,
            student_explanation=student_explanation,
            question_image=processed_q_img,
            attempt_image=processed_a_img,
        )
    except AnalysisInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    initial_msg = (
        analysis.mistake_detail.initial_teacher_message
        if analysis.mistake_detail
        else "Every step in your solution is mathematically valid! Nice job."
    )
    save_analysis_session(analysis, learner_state, initial_msg)
    return analysis


@router.post("/analyze/confirm-steps", response_model=SessionDetail)
def confirm_or_edit_steps(payload: ConfirmStepsRequest) -> SessionDetail:
    existing = get_session_detail(payload.session_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    try:
        analysis, learner_state = analyze_student_work(
            question_text=payload.question,
            manual_steps=payload.steps,
            student_explanation=None,
            question_image=None,
            attempt_image=None,
            existing_session_id=payload.session_id,
            prefer_ai=(existing.analysis.mode == "live_ai"),
        )
    except AnalysisInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Preserve uploaded image previews if they existed
    analysis.question_image_preview = existing.analysis.question_image_preview
    analysis.attempt_image_preview = existing.analysis.attempt_image_preview
    replace_session_steps(payload.session_id, analysis, learner_state)

    msg = (
        f"Updated steps confirmed! {analysis.mistake_detail.initial_teacher_message}"
        if analysis.mistake_detail
        else "Updated steps confirmed — all steps are now mathematically valid!"
    )
    append_interaction(payload.session_id, "tutor", msg, learner_state.current_hint_level)

    updated = get_session_detail(payload.session_id)
    assert updated is not None
    return updated


@router.post("/tutor/hint", response_model=TutorActionResponse)
def get_tutor_hint(payload: TutorHintRequest) -> TutorActionResponse:
    session = get_session_detail(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    result = request_next_hint(
        analysis=session.analysis,
        state=session.learner_state,
        requested_level=payload.requested_level,
        prefer_simpler=payload.prefer_simpler,
    )
    append_interaction(
        payload.session_id,
        "student",
        "Can I get a simpler explanation?" if payload.prefer_simpler else "Could I get another hint?",
        result.hint_level_used,
    )
    append_interaction(
        payload.session_id,
        "tutor",
        result.tutor_message,
        result.hint_level_used,
    )
    update_learner_state(result.learner_state)
    return result


@router.post("/tutor/respond", response_model=TutorActionResponse)
def respond_to_tutor(payload: TutorRespondRequest) -> TutorActionResponse:
    session = get_session_detail(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    append_interaction(
        payload.session_id,
        "student",
        payload.student_message,
        session.learner_state.current_hint_level,
    )
    result = evaluate_student_response(
        analysis=session.analysis,
        state=session.learner_state,
        student_message=payload.student_message,
    )
    append_interaction(
        payload.session_id,
        "tutor",
        result.tutor_message,
        result.hint_level_used,
    )
    update_learner_state(result.learner_state)
    return result


@router.post("/tutor/reattempt", response_model=TutorActionResponse)
def reattempt_step(payload: ReattemptRequest) -> TutorActionResponse:
    session = get_session_detail(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    append_interaction(
        payload.session_id,
        "student",
        f"[Step Retry] {payload.corrected_step}",
        session.learner_state.current_hint_level,
    )
    result = evaluate_step_reattempt(
        analysis=session.analysis,
        state=session.learner_state,
        corrected_step=payload.corrected_step,
    )
    append_interaction(
        payload.session_id,
        "tutor",
        result.tutor_message,
        result.hint_level_used,
    )
    update_learner_state(result.learner_state)
    return result


@router.post("/tutor/reflect", response_model=TutorActionResponse)
def submit_reflection(payload: ReflectionRequest) -> TutorActionResponse:
    session = get_session_detail(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    append_interaction(
        payload.session_id,
        "student",
        f"[Reflection] {payload.reflection}",
        session.learner_state.current_hint_level,
    )
    result = evaluate_final_reflection(
        analysis=session.analysis,
        state=session.learner_state,
        reflection=payload.reflection,
    )
    append_interaction(
        payload.session_id,
        "tutor",
        result.tutor_message,
        result.hint_level_used,
    )
    update_learner_state(result.learner_state)
    return result


@router.post("/tutor/reveal-solution", response_model=TutorActionResponse)
def reveal_full_solution(payload: RevealSolutionRequest) -> TutorActionResponse:
    session = get_session_detail(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")

    result = unlock_full_solution(session.analysis, session.learner_state)
    if result.full_solution_steps:
        append_interaction(
            payload.session_id,
            "tutor",
            result.tutor_message,
            result.hint_level_used,
        )
        update_learner_state(result.learner_state)
    return result


@router.get("/sessions", response_model=SessionsListResponse)
def get_all_sessions() -> SessionsListResponse:
    return list_sessions()


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def get_single_session(session_id: str) -> SessionDetail:
    session = get_session_detail(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Learning session not found.")
    return session


@router.get("/demo/scenarios", response_model=list[DemoScenarioSummary])
def get_demo_scenarios() -> list[DemoScenarioSummary]:
    return list_demo_scenarios()


@router.get("/demo/scenarios/{scenario_id}", response_model=DemoScenarioDetail)
def get_single_demo_scenario(scenario_id: str) -> DemoScenarioDetail:
    detail = get_demo_scenario_detail(scenario_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Demo scenario not found.")
    return detail


@router.post("/demo/start", response_model=SessionDetail)
def start_demo_session(payload: DemoStartRequest) -> SessionDetail:
    session_id = f"demo-{uuid.uuid4().hex[:10]}"
    try:
        analysis = build_demo_analysis(payload.scenario_id, session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    learner_state = LearnerState(
        session_id=session_id,
        current_mistake_step=analysis.first_incorrect_step,
        current_hint_level=1,
        failed_attempts=0,
        understanding_status="initial",
        teaching_strategy="socratic_nudge",
        concept=(
            analysis.mistake_detail.underlying_concept
            if analysis.mistake_detail
            else analysis.topic
        ),
        mistake_corrected=False,
    )
    initial_msg = (
        analysis.mistake_detail.initial_teacher_message
        if analysis.mistake_detail
        else "Let's review your steps together."
    )
    save_analysis_session(analysis, learner_state, initial_msg)
    detail = get_session_detail(session_id)
    assert detail is not None
    return detail
