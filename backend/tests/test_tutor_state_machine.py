import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas.tutor import LearnerState
from app.services.demo_service import build_demo_analysis
from app.services.tutor_service import (
    evaluate_final_reflection,
    evaluate_step_reattempt,
    evaluate_student_response,
    unlock_full_solution,
)


def _init_demo_state(scenario_id: str = "linear_distributive"):
    analysis = build_demo_analysis(scenario_id, "test-session")
    state = LearnerState(
        session_id="test-session",
        current_mistake_step=analysis.first_incorrect_step,
        current_hint_level=1,
        failed_attempts=0,
        understanding_status="initial",
        teaching_strategy="socratic_nudge",
        concept=analysis.mistake_detail.underlying_concept if analysis.mistake_detail else "",
        mistake_corrected=False,
    )
    return analysis, state


def test_quick_learner_progression():
    analysis, state = _init_demo_state()
    res1 = evaluate_student_response(
        analysis,
        state,
        "Oh! I forgot to multiply 2 by 3, so it should be 2x + 6 = 14.",
    )
    assert res1.adapted_due_to_confusion is False
    assert res1.learner_state.understanding_status == "understood"
    assert res1.prompt_for_reattempt is True
    assert res1.learner_state.current_hint_level == 1

    res2 = evaluate_step_reattempt(analysis, res1.learner_state, "2x + 6 = 14")
    assert res2.mistake_resolved is True
    assert res2.prompt_for_reflection is True

    res3 = evaluate_final_reflection(
        analysis,
        res2.learner_state,
        "Multiply the outside factor by every term inside the bracket.",
    )
    assert res3.learner_state.reflection_completed is True
    assert res3.learner_state.understanding_status == "completed"


def test_struggling_learner_adapts_strategy():
    analysis, state = _init_demo_state()
    # Turn 1: confused
    res1 = evaluate_student_response(
        analysis, state, "I don't understand. Isn't 3 just a constant?"
    )
    assert res1.adapted_due_to_confusion is True
    assert res1.learner_state.failed_attempts == 1
    assert res1.learner_state.current_hint_level == 2
    assert res1.strategy_used == "conceptual_clue"

    # Turn 2: still confused -> adapts to Level 3 simpler example
    res2 = evaluate_student_response(
        analysis, res1.learner_state, "Still confused, why does 2 change the 3?"
    )
    assert res2.adapted_due_to_confusion is True
    assert res2.learner_state.failed_attempts == 2
    assert res2.learner_state.current_hint_level == 3
    assert res2.strategy_used == "simpler_example"
    assert "3(a + 2)" in res2.tutor_message

    # Turn 3: breakthrough
    res3 = evaluate_student_response(
        analysis, res2.learner_state, "Oh! So 2 times 3 gives 6, making 2x + 6?"
    )
    assert res3.learner_state.understanding_status == "understood"
    assert res3.prompt_for_reattempt is True


def test_solution_gated_before_engagement():
    analysis, state = _init_demo_state()
    res = unlock_full_solution(analysis, state)
    assert res.full_solution_steps is None
    assert res.can_reveal_solution is False
