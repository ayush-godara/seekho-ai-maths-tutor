import json
import logging
import re
from typing import Optional

from app.config import get_settings
from app.schemas.analysis import AnalysisResult, ProgressiveHints
from app.schemas.tutor import (
    LearnerState,
    TeachingStrategy,
    TutorActionResponse,
)
from app.services.demo_service import DEMO_SCENARIOS
from app.services.math_validator import verify_step_reattempt

logger = logging.getLogger(__name__)


CONFUSION_PHRASES = (
    "don't understand",
    "dont understand",
    "do not understand",
    "confused",
    "still lost",
    "no idea",
    "i'm lost",
    "im lost",
    "stuck",
    "idk",
    "i don't know",
    "i dont know",
    "why",
    "isn't",
    "isnt",
    "shouldn't",
    "shouldnt",
    "thought",
    "explain",
    "simpler",
    "easier",
    "help",
)

STRATEGY_BY_LEVEL: dict[int, TeachingStrategy] = {
    1: "socratic_nudge",
    2: "conceptual_clue",
    3: "simpler_example",
    4: "partial_scaffold",
    5: "direct_breakdown",
}


def _get_hint_text(hints: Optional[ProgressiveHints], level: int) -> str:
    if hints is None:
        return "Take another look at the step we highlighted and check every term carefully."
    mapping = {
        1: hints.level_1_gentle_nudge,
        2: hints.level_2_conceptual_clue,
        3: hints.level_3_guided_example,
        4: hints.level_4_partial_guidance,
        5: hints.level_5_clear_explanation,
    }
    return mapping.get(level, hints.level_5_clear_explanation)


def _detect_student_understanding(
    student_message: str,
    analysis: AnalysisResult,
) -> tuple[bool, bool]:
    """
    Returns (understood, confused).
    Uses SymPy first if the message looks like an equation/expression matching the expected step,
    then checks scenario keywords and explicit confusion markers.
    """
    msg_lower = student_message.lower().strip()

    # Check if student expressed explicit confusion or doubt first
    explicit_confusion = any(phrase in msg_lower for phrase in CONFUSION_PHRASES)

    # Check if student included a candidate math expression matching expected step
    if analysis.mistake_detail:
        prev_step = (
            analysis.steps[analysis.mistake_detail.step_number - 2].expression
            if analysis.mistake_detail.step_number >= 2
            else analysis.question
        )
        # Extract candidate equation segment (ignoring surrounding English prose) if present
        eq_match = re.search(
            r"([0-9A-Za-z()+\-*/^.\s]{1,40}=\s*[0-9A-Za-z()+\-*/^.\s]{1,40})",
            student_message,
        )
        if eq_match:
            candidate_eq = eq_match.group(1).strip()
            # Strip leading English words before the algebraic token
            candidate_eq = re.sub(r"^(?:[a-z]{2,}\s+)+", "", candidate_eq, flags=re.IGNORECASE).strip()
            reattempt = verify_step_reattempt(
                prev_step, analysis.mistake_detail.expected_step, candidate_eq
            )
            if reattempt.is_correct:
                return True, False

        expected_clean = analysis.mistake_detail.expected_step.replace(" ", "").lower()
        if expected_clean and expected_clean in msg_lower.replace(" ", ""):
            return True, False

    # Check scenario-specific conceptual keywords when not negated by confusion markers
    if analysis.scenario_id and analysis.scenario_id in DEMO_SCENARIOS:
        scenario = DEMO_SCENARIOS[analysis.scenario_id]
        matched_keywords = [
            kw for kw in scenario.understanding_keywords if kw in msg_lower
        ]
        # Phrases like "why does 2 change the 3?" might mention numbers, so require lack of strong confusion phrase
        # unless student explicitly expresses realization ("oh!", "so ", "got it", "makes sense")
        realization_cues = ("oh", "aha", "got it", "makes sense", "so it", "means ", "forgot", "should be")
        has_realization = any(cue in msg_lower for cue in realization_cues)
        if matched_keywords and (not explicit_confusion or has_realization):
            return True, False

    if explicit_confusion:
        return False, True

    # Short affirmative or vague responses without conceptual explanation
    if any(w in msg_lower for w in ("yes", "maybe", "guess", "not sure")):
        return False, True

    # Generic reasonable conceptual answer when in live/manual mode without scenario keywords
    if not analysis.scenario_id and len(msg_lower.split()) >= 5 and not explicit_confusion:
        return True, False

    return False, True


def _try_gemini_tutor_reply(
    analysis: AnalysisResult,
    state: LearnerState,
    student_message: str,
) -> Optional[str]:
    settings = get_settings()
    if not settings.ai_configured or analysis.mode != "live_ai":
        return None

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        system = (
            "You are ThinkBack AI, a warm, Socratic Class 10 maths tutor. "
            "Never dump the entire final solution automatically. Adapt strictly to the learner state JSON. "
            "If the student is confused, switch to simpler language and give a concrete smaller example. "
            "If the student understood, affirm briefly without over-explaining and invite them to fix the incorrect step."
        )
        context = {
            "question": analysis.question,
            "mistake": analysis.mistake_detail.model_dump() if analysis.mistake_detail else None,
            "learner_state": state.model_dump(),
            "student_message": student_message,
        }
        resp = client.models.generate_content(
            model=settings.gemini_model,
            contents=[system, json.dumps(context)],
            config=types.GenerateContentConfig(temperature=0.35),
        )
        text = (resp.text or "").strip()
        return text or None
    except Exception as exc:
        logger.warning("Gemini tutor reply fallback triggered: %s", type(exc).__name__)
        return None


def request_next_hint(
    analysis: AnalysisResult,
    state: LearnerState,
    requested_level: Optional[int] = None,
    prefer_simpler: bool = False,
) -> TutorActionResponse:
    if analysis.all_steps_correct or state.mistake_corrected:
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message="You've already corrected this step! Would you like to share what you learned from this mistake?",
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used="verify_and_praise",
            mistake_resolved=state.mistake_corrected,
            prompt_for_reflection=not state.reflection_completed,
            can_reveal_solution=True,
        )

    next_level = requested_level if requested_level is not None else min(5, state.current_hint_level + 1)
    if prefer_simpler and next_level < 3:
        next_level = 3

    strategy = STRATEGY_BY_LEVEL.get(next_level, "direct_breakdown")
    hint_text = _get_hint_text(analysis.hints, next_level)

    prefix = ""
    if prefer_simpler:
        prefix = "Let's slow down and look at this in simpler terms. "
    elif next_level == 3:
        prefix = "Let's step back with an easier example first. "

    state.current_hint_level = next_level
    state.teaching_strategy = strategy
    if state.understanding_status == "initial":
        state.understanding_status = "exploring"

    return TutorActionResponse(
        session_id=state.session_id,
        tutor_message=f"{prefix}{hint_text}",
        learner_state=state,
        hint_level_used=next_level,
        strategy_used=strategy,
        adapted_due_to_confusion=prefer_simpler,
        can_reveal_solution=next_level >= 3 or state.failed_attempts >= 2,
    )


def evaluate_student_response(
    analysis: AnalysisResult,
    state: LearnerState,
    student_message: str,
) -> TutorActionResponse:
    state.response_history.append(student_message)

    if analysis.all_steps_correct:
        state.understanding_status = "completed"
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message="All of your steps are already mathematically valid! Great work.",
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used="verify_and_praise",
            mistake_resolved=True,
            can_reveal_solution=True,
        )

    understood, confused = _detect_student_understanding(student_message, analysis)

    if understood:
        state.understanding_status = "understood"
        state.teaching_strategy = "verify_and_praise"
        step_num = analysis.first_incorrect_step or 1

        ai_reply = _try_gemini_tutor_reply(analysis, state, student_message)
        tutor_msg = ai_reply or (
            f"Yes, exactly right! You spotted the exact issue in Step {step_num}. "
            f"Now try rewriting Step {step_num} cleanly using the Retry Step box below."
        )
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message=tutor_msg,
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used="verify_and_praise",
            adapted_due_to_confusion=False,
            prompt_for_reattempt=True,
            can_reveal_solution=True,
        )

    # Student is confused or gave an incorrect reasoning attempt -> ADAPT strategy!
    state.failed_attempts += 1
    next_level = min(5, max(state.current_hint_level + 1, 2))
    # If student explicitly expresses confusion twice, jump straight to Level 3 simpler example
    if state.failed_attempts >= 2 and next_level < 3:
        next_level = 3

    state.current_hint_level = next_level
    state.understanding_status = "confused"
    state.teaching_strategy = STRATEGY_BY_LEVEL.get(next_level, "simpler_example")

    ai_reply = _try_gemini_tutor_reply(analysis, state, student_message)
    hint_text = _get_hint_text(analysis.hints, next_level)

    if ai_reply:
        tutor_msg = ai_reply
    elif next_level == 2:
        tutor_msg = (
            "That's a super common thought — let's unpack it together without rushing. "
            f"{hint_text}"
        )
    elif next_level == 3:
        tutor_msg = (
            "I hear you — let's switch to simpler language and try a smaller example first. "
            f"{hint_text}"
        )
    elif next_level == 4:
        tutor_msg = (
            "No worries at all, let's break it into an even smaller piece. "
            f"{hint_text}"
        )
    else:
        tutor_msg = (
            "Let's walk through just this single step together so it clicks clearly. "
            f"{hint_text}"
        )

    return TutorActionResponse(
        session_id=state.session_id,
        tutor_message=tutor_msg,
        learner_state=state,
        hint_level_used=next_level,
        strategy_used=state.teaching_strategy,
        adapted_due_to_confusion=True,
        can_reveal_solution=next_level >= 3 or state.failed_attempts >= 2,
    )


def evaluate_step_reattempt(
    analysis: AnalysisResult,
    state: LearnerState,
    corrected_step: str,
) -> TutorActionResponse:
    if not analysis.mistake_detail:
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message="There is no incorrect step to fix in this session.",
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used="verify_and_praise",
            mistake_resolved=True,
        )

    err_num = analysis.mistake_detail.step_number
    prev_step = (
        analysis.steps[err_num - 2].expression if err_num >= 2 else analysis.question
    )
    check = verify_step_reattempt(
        reference_previous_step=prev_step,
        expected_step=analysis.mistake_detail.expected_step,
        student_reattempt=corrected_step,
    )

    if check.is_correct:
        state.mistake_corrected = True
        state.understanding_status = "corrected"
        state.teaching_strategy = "verify_and_praise"
        state.full_solution_unlocked = True
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message=(
                f"{check.feedback}\n\n"
                "Final Reflection: In one short sentence, what did you learn from this mistake?"
            ),
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used="verify_and_praise",
            mistake_resolved=True,
            prompt_for_reflection=True,
            can_reveal_solution=True,
            verification_method="sympy" if check.sympy_verified else "exact_match",
        )

    state.failed_attempts += 1
    next_level = min(5, state.current_hint_level + 1)
    state.current_hint_level = next_level
    state.understanding_status = "confused"
    state.teaching_strategy = STRATEGY_BY_LEVEL.get(next_level, "partial_scaffold")
    hint_text = _get_hint_text(analysis.hints, next_level)

    return TutorActionResponse(
        session_id=state.session_id,
        tutor_message=f"{check.feedback}\n\nHint: {hint_text}",
        learner_state=state,
        hint_level_used=next_level,
        strategy_used=state.teaching_strategy,
        adapted_due_to_confusion=True,
        prompt_for_reattempt=True,
        can_reveal_solution=next_level >= 3 or state.failed_attempts >= 2,
        verification_method="sympy" if check.sympy_verified else "pattern_check",
    )


def evaluate_final_reflection(
    analysis: AnalysisResult,
    state: LearnerState,
    reflection: str,
) -> TutorActionResponse:
    words = [w for w in reflection.strip().split() if w]
    concept_terms = (
        analysis.mistake_detail.underlying_concept.lower().split()
        if analysis.mistake_detail
        else []
    )
    ref_lower = reflection.lower()

    meaningful = len(words) >= 4 or any(
        len(term) > 3 and term in ref_lower for term in concept_terms
    )

    state.final_reflection = reflection.strip()
    state.reflection_completed = True
    state.understanding_status = "completed"
    state.full_solution_unlocked = True

    if meaningful:
        msg = (
            "Wonderful reflection! Articulating *why* the rule works in your own words locks in the concept. "
            "This session has been saved to your Learning History."
        )
    else:
        msg = (
            f"Thanks for reflecting! Keep this takeaway in mind: {analysis.mistake_detail.underlying_concept if analysis.mistake_detail else 'check every step carefully'}. "
            "Your progress is saved to Learning History."
        )

    return TutorActionResponse(
        session_id=state.session_id,
        tutor_message=msg,
        learner_state=state,
        hint_level_used=state.current_hint_level,
        strategy_used="verify_and_praise",
        mistake_resolved=True,
        can_reveal_solution=True,
        full_solution_steps=analysis.full_worked_solution,
    )


def unlock_full_solution(
    analysis: AnalysisResult,
    state: LearnerState,
) -> TutorActionResponse:
    # Enforce "never reveal automatically before student engages"
    if (
        not state.mistake_corrected
        and state.failed_attempts == 0
        and len(state.response_history) == 0
        and state.current_hint_level < 2
    ):
        return TutorActionResponse(
            session_id=state.session_id,
            tutor_message=(
                "Try at least one hint or share your thinking on the highlighted step first! "
                "ThinkBack AI only unlocks the full worked solution after you attempt the guided process."
            ),
            learner_state=state,
            hint_level_used=state.current_hint_level,
            strategy_used=state.teaching_strategy,
            can_reveal_solution=False,
        )

    state.full_solution_unlocked = True
    return TutorActionResponse(
        session_id=state.session_id,
        tutor_message="Here is the complete worked solution for your review:",
        learner_state=state,
        hint_level_used=state.current_hint_level,
        strategy_used=state.teaching_strategy,
        mistake_resolved=state.mistake_corrected,
        can_reveal_solution=True,
        full_solution_steps=analysis.full_worked_solution,
    )
