import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.math_validator import validate_steps_with_sympy, verify_step_reattempt


def test_distributive_error_detection_and_dependent_steps():
    outcome = validate_steps_with_sympy(
        "Solve: 2(x + 3) = 14",
        [
            "2(x + 3) = 14",
            "2x + 3 = 14",
            "2x = 11",
            "x = 5.5",
        ],
    )
    assert outcome.sympy_verified is True
    assert outcome.first_incorrect_step == 2
    assert outcome.steps[0].status == "correct"
    assert outcome.steps[1].status == "incorrect"
    assert outcome.steps[1].error_category == "Incorrect distribution"
    assert outcome.steps[2].status == "dependent_error"
    assert outcome.steps[3].status == "dependent_error"


def test_quadratic_sign_error_detection():
    outcome = validate_steps_with_sympy(
        "Solve: x^2 - 5x + 6 = 0",
        [
            "x^2 - 5x + 6 = 0",
            "x^2 - 2x - 3x + 6 = 0",
            "(x + 2)(x + 3) = 0",
        ],
    )
    assert outcome.sympy_verified is True
    assert outcome.first_incorrect_step == 3
    assert outcome.steps[2].error_category == "Sign error"


def test_valid_solution_all_correct():
    outcome = validate_steps_with_sympy(
        "Solve: 2(x + 3) = 14",
        [
            "2(x + 3) = 14",
            "2x + 6 = 14",
            "2x = 8",
            "x = 4",
        ],
    )
    assert outcome.sympy_verified is True
    assert outcome.first_incorrect_step is None
    assert all(s.status == "correct" for s in outcome.steps)


def test_non_algebraic_text_does_not_claim_sympy_verified():
    outcome = validate_steps_with_sympy(
        "Prove DE || BC in triangle ABC",
        [
            "By BPT AD/DB = AE/EC",
            "Therefore DE is parallel to BC",
        ],
    )
    assert outcome.sympy_verified is False
    assert all(s.verification_source != "sympy_verified" for s in outcome.steps)


def test_reattempt_verification_rejects_wrong_and_accepts_right():
    bad = verify_step_reattempt("2(x + 3) = 14", "2x + 6 = 14", "2x + 3 = 14")
    assert bad.is_correct is False
    assert bad.sympy_verified is True

    repeated = verify_step_reattempt("2(x + 3) = 14", "2x + 6 = 14", "2(x + 3) = 14")
    assert repeated.is_correct is False

    good = verify_step_reattempt("2(x + 3) = 14", "2x + 6 = 14", "2x + 6 = 14")
    assert good.is_correct is True
    assert good.sympy_verified is True
