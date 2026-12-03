from typing import Optional
import uuid

from app.config import get_settings
from app.schemas.analysis import (
    AnalysisResult,
    ConfidenceLevel,
    ErrorCategory,
    MistakeDetail,
    ProcessingStage,
    ProgressiveHints,
    SolutionStep,
)
from app.schemas.tutor import LearnerState
from app.services.image_processor import ProcessedImage
from app.services.math_validator import validate_steps_with_sympy
from app.services.vision_service import VisionServiceError, extract_and_diagnose_with_gemini


ALLOWED_ERROR_CATEGORIES: set[str] = {
    "Arithmetic error",
    "Sign error",
    "Incorrect distribution",
    "Incorrect factorization",
    "Incorrect equation transformation",
    "Formula misunderstanding",
    "Missing operation",
    "Conceptual misunderstanding",
    "Not enough information to determine",
    "None",
}


class AnalysisInputError(ValueError):
    """Raised when analysis inputs are insufficient or require live OCR without an API key."""


def _normalize_error_category(cat: str) -> ErrorCategory:
    if cat in ALLOWED_ERROR_CATEGORIES:
        return cat  # type: ignore[return-value]
    return "Conceptual misunderstanding"


def _normalize_confidence(conf: str, uncertain_list: list[str]) -> ConfidenceLevel:
    if uncertain_list:
        return "Uncertain handwriting"
    if conf in {"High confidence", "Needs confirmation", "Uncertain handwriting"}:
        return conf  # type: ignore[return-value]
    return "Needs confirmation"


def _build_generic_hints_for_sympy_error(
    error_cat: ErrorCategory,
    student_step: str,
    prev_step: str,
    expected_step: str,
) -> ProgressiveHints:
    if error_cat == "Incorrect distribution":
        return ProgressiveHints(
            level_1_gentle_nudge=(
                f"Look closely at how `{prev_step}` became `{student_step}`. "
                "When multiplying out brackets, did the outside factor reach every term inside?"
            ),
            level_2_conceptual_clue=(
                "Use the distributive property: `a(b + c) = ab + ac`. Every term inside the bracket gets multiplied."
            ),
            level_3_guided_example=(
                "Try a quick parallel example: `3(a + 2) = 3a + 6`. Notice `3` multiplies both `a` and `2`."
            ),
            level_4_partial_guidance=(
                f"Start from `{prev_step}` and multiply each term inside the parentheses one by one."
            ),
            level_5_clear_explanation=(
                f"Applying full distribution to `{prev_step}` gives `{expected_step}`. Try writing that step cleanly."
            ),
        )
    if error_cat == "Sign error":
        return ProgressiveHints(
            level_1_gentle_nudge=(
                f"Check the `+` and `-` signs in `{student_step}` compared to `{prev_step}`."
            ),
            level_2_conceptual_clue=(
                "When moving a term across the `=` sign, remember to apply the opposite operation on both sides (so its sign flips)."
            ),
            level_3_guided_example=(
                "For example, in `x - 4 = 10`, adding `4` to both sides gives `x = 10 + 4 = 14`, not `10 - 4`."
            ),
            level_4_partial_guidance=f"Look at the terms in `{prev_step}` and track each sign carefully.",
            level_5_clear_explanation=f"With the corrected sign, this step becomes `{expected_step}`.",
        )
    return ProgressiveHints(
        level_1_gentle_nudge=(
            f"Compare `{prev_step}` and `{student_step}` — are both sides still mathematically equal?"
        ),
        level_2_conceptual_clue=(
            "Whatever operation you perform on one side of an equation, apply the exact same operation to the other side."
        ),
        level_3_guided_example=(
            "For example, if `2x + 4 = 10`, subtracting `4` from both sides gives `2x = 6`, keeping both sides balanced."
        ),
        level_4_partial_guidance=f"Re-evaluate the algebraic transformation from `{prev_step}` carefully.",
        level_5_clear_explanation=f"The valid transformation from `{prev_step}` is `{expected_step}`.",
    )


def analyze_student_work(
    question_text: Optional[str],
    manual_steps: Optional[list[str]],
    student_explanation: Optional[str],
    question_image: Optional[ProcessedImage],
    attempt_image: Optional[ProcessedImage],
    existing_session_id: Optional[str] = None,
    prefer_ai: bool = False,
) -> tuple[AnalysisResult, LearnerState]:
    settings = get_settings()
    session_id = existing_session_id or str(uuid.uuid4())[:12]
    stages: list[ProcessingStage] = []

    has_images = question_image is not None or attempt_image is not None
    clean_question = (question_text or "").strip()
    clean_steps = [s.strip() for s in (manual_steps or []) if s.strip()]

    if not clean_question and question_image is None:
        raise AnalysisInputError("Please provide a mathematics question (upload an image or type it).")
    if not clean_steps and attempt_image is None:
        raise AnalysisInputError("Please provide your attempted solution (upload a notebook photo or enter steps).")

    # Pre-check SymPy for text-only submissions so non-algebraic topics (e.g., Geometry/Statistics)
    # can cleanly route to Gemini when AI is configured, while parseable algebra stays fast in manual_sympy.
    sympy_precheck = (
        validate_steps_with_sympy(clean_question, clean_steps)
        if (not has_images and clean_steps and not prefer_ai)
        else None
    )
    needs_ai_for_non_algebraic_text = (
        sympy_precheck is not None and not sympy_precheck.sympy_verified
    )

    # Case 1: Live AI Vision/Reasoning when API key is configured and either images are present,
    # live_ai mode is preferred (e.g., confirming steps in a live_ai session), or text is non-algebraic.
    if settings.ai_configured and (
        has_images or not clean_steps or prefer_ai or needs_ai_for_non_algebraic_text
    ):
        try:
            vision = extract_and_diagnose_with_gemini(
                question_image=question_image,
                attempt_image=attempt_image,
                question_text=clean_question or None,
                manual_attempt_steps=clean_steps or None,
                student_explanation=student_explanation,
            )
            extracted_question = clean_question if (prefer_ai and clean_question) else (vision.question or clean_question)
            extracted_steps = clean_steps if (prefer_ai and clean_steps) else (vision.steps or clean_steps)
            stages.append(
                ProcessingStage(
                    stage="Reading your question",
                    status="completed",
                    detail="Extracted question using multimodal vision model.",
                )
            )
            stages.append(
                ProcessingStage(
                    stage="Understanding your handwriting",
                    status="completed",
                    detail=(
                        f"Transcribed {len(extracted_steps)} handwritten line(s)."
                        if not vision.uncertain_expressions
                        else f"Transcribed {len(extracted_steps)} line(s) with {len(vision.uncertain_expressions)} uncertain expression(s) flagged for confirmation."
                    ),
                )
            )
            stages.append(
                ProcessingStage(
                    stage="Breaking down your solution",
                    status="completed",
                    detail="Structured attempt into sequential steps.",
                )
            )

            sympy_outcome = validate_steps_with_sympy(extracted_question, extracted_steps)
            stages.append(
                ProcessingStage(
                    stage="Checking mathematical steps",
                    status="completed" if sympy_outcome.sympy_verified else "fallback",
                    detail=sympy_outcome.verification_note,
                )
            )

            # Prefer SymPy's exact first_incorrect_step when SymPy successfully parsed the steps
            if sympy_outcome.sympy_verified:
                steps = sympy_outcome.steps
                first_err = sympy_outcome.first_incorrect_step
            else:
                raw_first = vision.ai_first_incorrect_step
                first_err = raw_first if (raw_first is not None and raw_first >= 1) else None
                steps = []
                for idx, expr in enumerate(extracted_steps):
                    num = idx + 1
                    if first_err is None:
                        status = "correct"
                    elif num < first_err:
                        status = "correct"
                    elif num == first_err:
                        status = "incorrect"
                    else:
                        status = "dependent_error"
                    steps.append(
                        SolutionStep(
                            step_number=num,
                            expression=expr,
                            status=status,  # type: ignore[arg-type]
                            error_category=(
                                _normalize_error_category(vision.ai_error_category)
                                if num == first_err
                                else "None"
                            ),
                            explanation=(
                                vision.ai_exact_error
                                if num == first_err
                                else (
                                    "Valid step."
                                    if status == "correct"
                                    else f"Carries forward Step {first_err}'s mistake."
                                )
                            ),
                            expected_transformation=vision.ai_expected_step if num == first_err else None,
                            verification_source="ai_diagnostic",
                            handwriting_uncertain=any(u in expr for u in vision.uncertain_expressions),
                        )
                    )

            confidence = _normalize_confidence(vision.thinking_confidence, vision.uncertain_expressions)
            all_correct = first_err is None

            mistake_detail: Optional[MistakeDetail] = None
            hints: Optional[ProgressiveHints] = None
            if first_err is not None and 1 <= first_err <= len(steps):
                err_step = steps[first_err - 1]
                prev_expr = steps[first_err - 2].expression if first_err >= 2 else extracted_question
                ai_agrees_with_step = (
                    not sympy_outcome.sympy_verified
                    or vision.ai_first_incorrect_step == first_err
                )
                err_cat = (
                    err_step.error_category
                    if err_step.error_category != "None"
                    else _normalize_error_category(vision.ai_error_category)
                )
                expected = (
                    err_step.expected_transformation
                    or (vision.ai_expected_step if ai_agrees_with_step else "")
                    or "Check algebraic equivalence"
                )
                fallback_hints = _build_generic_hints_for_sympy_error(
                    err_cat,
                    err_step.expression,
                    prev_expr,
                    expected,
                )
                mistake_detail = MistakeDetail(
                    step_number=first_err,
                    student_step=err_step.expression,
                    expected_step=expected,
                    exact_error=(
                        (vision.ai_exact_error or err_step.explanation)
                        if ai_agrees_with_step
                        else err_step.explanation
                    ),
                    why_reasoning_is_incorrect=(
                        (vision.ai_why_incorrect or err_step.explanation)
                        if ai_agrees_with_step
                        else err_step.explanation
                    ),
                    underlying_concept=(
                        vision.ai_underlying_concept
                        if (ai_agrees_with_step and vision.ai_underlying_concept)
                        else f"{vision.topic} — {err_cat}"
                    ),
                    error_category=err_cat,
                    visual_breakdown=(
                        vision.ai_visual_breakdown
                        if (ai_agrees_with_step and vision.ai_visual_breakdown)
                        else [
                            f"Previous valid step: {prev_expr}",
                            f"Your Step {first_err}: {err_step.expression}",
                            f"SymPy comparison: step transition failed at Step {first_err}.",
                        ]
                    ),
                    initial_teacher_message=(
                        vision.ai_initial_teacher_message
                        if (ai_agrees_with_step and vision.ai_initial_teacher_message)
                        else (
                            f"I checked your steps mathematically and noticed something interesting in Step {first_err} "
                            f"(`{err_step.expression}`). Compare it closely with `{prev_expr}` — what changed between those two lines?"
                        )
                    ),
                )
                hints = ProgressiveHints(
                    level_1_gentle_nudge=(
                        vision.hint_level_1
                        if (ai_agrees_with_step and vision.hint_level_1)
                        else fallback_hints.level_1_gentle_nudge
                    ),
                    level_2_conceptual_clue=(
                        vision.hint_level_2
                        if (ai_agrees_with_step and vision.hint_level_2)
                        else fallback_hints.level_2_conceptual_clue
                    ),
                    level_3_guided_example=(
                        vision.hint_level_3
                        if (ai_agrees_with_step and vision.hint_level_3)
                        else fallback_hints.level_3_guided_example
                    ),
                    level_4_partial_guidance=(
                        vision.hint_level_4
                        if (ai_agrees_with_step and vision.hint_level_4)
                        else fallback_hints.level_4_partial_guidance
                    ),
                    level_5_clear_explanation=(
                        vision.hint_level_5
                        if (ai_agrees_with_step and vision.hint_level_5)
                        else fallback_hints.level_5_clear_explanation
                    ),
                )

            stages.append(
                ProcessingStage(
                    stage="Finding where your thinking changed",
                    status="completed",
                    detail=(
                        f"Identified Step {first_err} as the first error."
                        if first_err
                        else "All steps appear valid!"
                    ),
                )
            )

            analysis = AnalysisResult(
                session_id=session_id,
                mode="live_ai",
                topic=vision.topic,
                question=extracted_question,
                recognized_attempt=extracted_steps,
                steps=steps,
                first_incorrect_step=first_err,
                mistake_detail=mistake_detail,
                all_steps_correct=all_correct,
                thinking_confidence=confidence,
                uncertain_expressions=vision.uncertain_expressions,
                sympy_verified=sympy_outcome.sympy_verified,
                verification_note=(
                    "Handwriting read by Gemini Vision; mathematical steps verified by SymPy."
                    if sympy_outcome.sympy_verified
                    else "Handwriting & reasoning analyzed by Gemini Vision (not symbolically proven by SymPy)."
                ),
                hints=hints,
                full_worked_solution=vision.full_worked_solution,
                processing_stages=stages,
                question_image_preview=question_image.preview_data_url if question_image else None,
                attempt_image_preview=attempt_image.preview_data_url if attempt_image else None,
            )

            learner_state = LearnerState(
                session_id=session_id,
                current_mistake_step=first_err,
                current_hint_level=1,
                failed_attempts=0,
                understanding_status="completed" if all_correct else "initial",
                teaching_strategy="verify_and_praise" if all_correct else "socratic_nudge",
                concept=mistake_detail.underlying_concept if mistake_detail else vision.topic,
                mistake_corrected=all_correct,
            )
            return analysis, learner_state
        except VisionServiceError as exc:
            if has_images and not clean_steps:
                raise AnalysisInputError(str(exc)) from exc
            if prefer_ai or needs_ai_for_non_algebraic_text:
                # Only fall through to SymPy below if SymPy can actually parse the steps;
                # otherwise surface the clean VisionServiceError message.
                fallback_sympy = validate_steps_with_sympy(clean_question, clean_steps)
                if not fallback_sympy.sympy_verified:
                    raise AnalysisInputError(str(exc)) from exc

    # Case 2: Images uploaded without API key and no manual steps -> refuse to fabricate OCR!
    if has_images and not clean_steps and not settings.ai_configured:
        raise AnalysisInputError(
            "No GEMINI_API_KEY is configured for live handwriting OCR. "
            "ThinkBack AI will never fabricate handwriting recognition results. "
            "Please either: (1) use one of the 8 verified Demo Scenarios, "
            "(2) enter your question and attempted steps manually for real SymPy verification, "
            "or (3) configure GEMINI_API_KEY in .env."
        )

    # Case 3: Manual steps provided -> Real SymPy symbolic validation (works without API key!)
    if not clean_steps:
        raise AnalysisInputError("Please enter at least one solution step to analyze.")

    stages.append(
        ProcessingStage(
            stage="Reading your question",
            status="completed",
            detail="Loaded typed mathematics question.",
        )
    )
    stages.append(
        ProcessingStage(
            stage="Understanding your handwriting",
            status="skipped",
            detail="Using manually entered solution steps (no handwriting OCR needed).",
        )
    )
    stages.append(
        ProcessingStage(
            stage="Breaking down your solution",
            status="completed",
            detail=f"Parsed {len(clean_steps)} mathematical step(s).",
        )
    )

    sympy_outcome = sympy_precheck or validate_steps_with_sympy(clean_question, clean_steps)
    if not sympy_outcome.sympy_verified:
        raise AnalysisInputError(
            "SymPy could not parse one or more of your manual steps as algebraic expressions/equations "
            "(and no Gemini API key is configured for prose math). "
            "Try clean equations like `2(x + 3) = 14` or launch a Demo Scenario."
        )

    stages.append(
        ProcessingStage(
            stage="Checking mathematical steps",
            status="completed",
            detail=sympy_outcome.verification_note,
        )
    )

    first_err = sympy_outcome.first_incorrect_step
    all_correct = first_err is None
    mistake_detail = None
    hints = None

    if first_err is not None:
        err_step = sympy_outcome.steps[first_err - 1]
        prev_expr = (
            sympy_outcome.steps[first_err - 2].expression
            if first_err >= 2
            else clean_question
        )
        expected = err_step.expected_transformation or "Equivalent algebraic form"
        mistake_detail = MistakeDetail(
            step_number=first_err,
            student_step=err_step.expression,
            expected_step=expected,
            exact_error=err_step.explanation,
            why_reasoning_is_incorrect=err_step.explanation,
            underlying_concept=f"Algebraic Equivalence & {err_step.error_category}",
            error_category=err_step.error_category,
            visual_breakdown=[
                f"Previous valid expression: {prev_expr}",
                f"Your Step {first_err}: {err_step.expression}",
                f"SymPy comparison: solution sets differ at Step {first_err}.",
            ],
            initial_teacher_message=(
                f"I checked your steps mathematically and noticed something in Step {first_err} "
                f"(`{err_step.expression}`). Compare it closely with `{prev_expr}` — what changed between those two lines?"
            ),
        )
        hints = _build_generic_hints_for_sympy_error(
            err_step.error_category,
            err_step.expression,
            prev_expr,
            expected,
        )

    stages.append(
        ProcessingStage(
            stage="Finding where your thinking changed",
            status="completed",
            detail=(
                f"SymPy pinpointed Step {first_err} ({sympy_outcome.steps[first_err - 1].error_category})."
                if first_err
                else "SymPy verified every step transition is mathematically valid!"
            ),
        )
    )

    analysis = AnalysisResult(
        session_id=session_id,
        mode="manual_sympy",
        topic="Algebra (SymPy Verified)",
        question=clean_question,
        recognized_attempt=clean_steps,
        steps=sympy_outcome.steps,
        first_incorrect_step=first_err,
        mistake_detail=mistake_detail,
        all_steps_correct=all_correct,
        thinking_confidence="High confidence",
        uncertain_expressions=[],
        sympy_verified=True,
        verification_note="Symbolic step verification performed directly with SymPy.",
        hints=hints,
        full_worked_solution=(
            [f"Step {s.step_number}: {s.expression}" for s in sympy_outcome.steps[: max(0, (first_err or 1) - 1)]]
            + ([f"Corrected Step {first_err}: {mistake_detail.expected_step}"] if mistake_detail else [])
        ),
        processing_stages=stages,
        question_image_preview=question_image.preview_data_url if question_image else None,
        attempt_image_preview=attempt_image.preview_data_url if attempt_image else None,
    )

    learner_state = LearnerState(
        session_id=session_id,
        current_mistake_step=first_err,
        current_hint_level=1,
        failed_attempts=0,
        understanding_status="completed" if all_correct else "initial",
        teaching_strategy="verify_and_praise" if all_correct else "socratic_nudge",
        concept=mistake_detail.underlying_concept if mistake_detail else "Algebra",
        mistake_corrected=all_correct,
    )
    return analysis, learner_state
