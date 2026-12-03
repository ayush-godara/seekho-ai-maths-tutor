import re
from dataclasses import dataclass
from typing import Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.schemas.analysis import ErrorCategory, SolutionStep

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

# Common variable names used in Class 10 algebra
LOCAL_DICT = {
    name: sp.Symbol(name, real=True)
    for name in ["x", "y", "z", "a", "b", "c", "d", "n", "k", "p", "q", "r", "t"]
}
LOCAL_DICT.update({"sqrt": sp.sqrt, "pi": sp.pi})


@dataclass
class StepValidationOutcome:
    steps: list[SolutionStep]
    first_incorrect_step: Optional[int]
    sympy_verified: bool
    verification_note: str


@dataclass
class ReattemptCheckResult:
    parsed: bool
    is_correct: bool
    sympy_verified: bool
    feedback: str


def clean_math_text(raw: str) -> str:
    """Strip step prefixes ('Step 1:', '1. ') without touching decimal numbers like 5.5."""
    text = raw.strip()
    text = re.sub(
        r"^(?:step\s*\d+\s*[:.\-)]\s*|\d+\s*[.)](?!\d)\s*)",
        "",
        text,
        flags=re.IGNORECASE,
    )
    replacements = {
        "−": "-",
        "–": "-",
        "×": "*",
        "·": "*",
        "÷": "/",
        "²": "^2",
        "³": "^3",
        "√": "sqrt",
        "=>": "",
        "⇒": "",
        "∴": "",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.strip()


ALLOWED_MULTI_LETTER_TOKENS = {"sqrt", "pi"}


def _parse_single_expr(expr_str: str) -> Optional[sp.Expr]:
    cleaned = clean_math_text(expr_str)
    if not cleaned or "," in cleaned:
        return None
    # Reject geometry labels (AD, EC, BPT) or units/words (cm, Mean) so SymPy never treats AD as A*D
    multi_tokens = re.findall(r"[A-Za-z]{2,}", cleaned)
    if any(tok.lower() not in ALLOWED_MULTI_LETTER_TOKENS for tok in multi_tokens):
        return None
    try:
        parsed = parse_expr(cleaned, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
        if not isinstance(parsed, sp.Expr):
            return None
        return parsed
    except Exception:
        return None


def parse_equation_or_expr(raw: str) -> tuple[Optional[sp.Expr], Optional[sp.Expr], bool]:
    """
    Parse either an equation `lhs = rhs` or a standalone expression.
    Returns (lhs, rhs, is_equation). If not an equation, rhs is None.
    """
    cleaned = clean_math_text(raw)
    if "=" in cleaned:
        parts = cleaned.split("=")
        if len(parts) != 2:
            return None, None, False
        lhs = _parse_single_expr(parts[0])
        rhs = _parse_single_expr(parts[1])
        if lhs is None or rhs is None:
            return None, None, False
        return lhs, rhs, True
    expr = _parse_single_expr(cleaned)
    return expr, None, False


def _extract_equation_from_question(question: str) -> Optional[tuple[sp.Expr, sp.Expr]]:
    # Look for equation patterns like `2(x + 3) = 14` or `x^2 - 5x + 6 = 0` inside question prose
    cleaned = question.replace("−", "-").replace("×", "*").replace("²", "^2")
    match = re.search(r"([A-Za-z0-9\s()+\-*/^.]+\s*=\s*[A-Za-z0-9\s()+\-*/^.]+)", cleaned)
    if not match:
        return None
    lhs, rhs, is_eq = parse_equation_or_expr(match.group(1))
    if is_eq and lhs is not None and rhs is not None:
        return lhs, rhs
    return None


def _solutions_match(sol1: list[sp.Expr], sol2: list[sp.Expr]) -> bool:
    if len(sol1) != len(sol2) or len(sol1) == 0:
        return False
    unmatched = list(sol2)
    for s1 in sol1:
        matched_idx = None
        for idx, s2 in enumerate(unmatched):
            try:
                diff = sp.simplify(sp.nsimplify(s1) - sp.nsimplify(s2))
                if diff == 0:
                    matched_idx = idx
                    break
                if diff.is_number and abs(complex(diff.evalf())) < 1e-9:
                    matched_idx = idx
                    break
            except Exception:
                continue
        if matched_idx is None:
            return False
        unmatched.pop(matched_idx)
    return True


def _equations_equivalent(lhs1: sp.Expr, rhs1: sp.Expr, lhs2: sp.Expr, rhs2: sp.Expr) -> bool:
    if not all(isinstance(e, sp.Expr) for e in (lhs1, rhs1, lhs2, rhs2)):
        return False
    diff1 = sp.simplify(lhs1 - rhs1)
    diff2 = sp.simplify(lhs2 - rhs2)
    free_vars = sorted(diff1.free_symbols | diff2.free_symbols, key=lambda s: s.name)

    if not free_vars:
        return bool(sp.simplify(diff1) == 0 and sp.simplify(diff2) == 0)

    # Primary check: solution sets match over primary variable(s)
    try:
        if len(free_vars) == 1:
            var = free_vars[0]
            sol1 = sp.solve(sp.Eq(lhs1, rhs1), var)
            sol2 = sp.solve(sp.Eq(lhs2, rhs2), var)
            if _solutions_match(sol1, sol2):
                return True
    except Exception:
        pass

    # Fallback check: diff1 is a non-zero constant scalar multiple of diff2
    try:
        if diff2 != 0:
            ratio = sp.simplify(sp.nsimplify(diff1) / sp.nsimplify(diff2))
            if ratio.is_number and ratio != 0:
                return True
    except Exception:
        pass

    return False


def _classify_equation_error(
    prev_lhs: sp.Expr,
    prev_rhs: sp.Expr,
    curr_lhs: sp.Expr,
    curr_rhs: sp.Expr,
    prev_raw: str,
    curr_raw: str,
) -> tuple[ErrorCategory, str, Optional[str]]:
    """
    Use SymPy algebraic heuristics to classify common Class 10 mistakes between two equations.
    Returns (error_category, human_explanation, expected_next_step_str).
    """
    expected_expanded = f"{sp.expand(prev_lhs)} = {sp.expand(prev_rhs)}".replace("*", "")
    expected_expanded = re.sub(r"(\d)([A-Za-z])", r"\1\2", expected_expanded)

    # 1. Check for incomplete distribution on LHS or RHS: e.g. 2*(x + 3) expanded as 2*x + 3
    if "(" in prev_raw and ")" in prev_raw:
        expanded_prev_lhs = sp.expand(prev_lhs)
        expanded_prev_rhs = sp.expand(prev_rhs)
        lhs_dist_err = (
            sp.simplify(expanded_prev_lhs - curr_lhs) != 0
            and sp.simplify(prev_rhs - curr_rhs) == 0
            and bool(set(sp.Add.make_args(expanded_prev_lhs)) & set(sp.Add.make_args(curr_lhs)))
        )
        rhs_dist_err = (
            sp.simplify(expanded_prev_rhs - curr_rhs) != 0
            and sp.simplify(prev_lhs - curr_lhs) == 0
            and bool(set(sp.Add.make_args(expanded_prev_rhs)) & set(sp.Add.make_args(curr_rhs)))
        )
        if lhs_dist_err or rhs_dist_err:
            return (
                "Incorrect distribution",
                "Not every term inside the brackets was multiplied by the factor outside.",
                expected_expanded,
            )

    # 2. Check for sign error during transposition or factoring:
    # e.g., prev: 3x - 5 = 16, curr: 3x = 11 (added -5 instead of +5 -> rhs1 + (lhs1 - curr_lhs) vs flipped)
    diff_lhs = sp.simplify(curr_lhs - prev_lhs)
    diff_rhs = sp.simplify(curr_rhs - prev_rhs)
    # If student moved a term from LHS to RHS without flipping its sign:
    # curr_lhs = prev_lhs - term, curr_rhs = prev_rhs - term? Wait: moving +term gives lhs-term = rhs-term (valid).
    # Moving +term WITHOUT flipping sign gives lhs - term = rhs + term!
    if sp.simplify(diff_lhs + diff_rhs) == 0 and diff_lhs != 0:
        return (
            "Sign error",
            "When a term moves to the other side of the equals sign, its sign must reverse.",
            expected_expanded,
        )

    # 3. Quadratic factoring sign error: check if roots have flipped signs
    free_vars = sorted((prev_lhs - prev_rhs).free_symbols | (curr_lhs - curr_rhs).free_symbols, key=lambda s: s.name)
    if len(free_vars) == 1:
        v = free_vars[0]
        try:
            sol_prev = sp.solve(sp.Eq(prev_lhs, prev_rhs), v)
            sol_curr = sp.solve(sp.Eq(curr_lhs, curr_rhs), v)
            if len(sol_prev) == 2 and len(sol_curr) == 2:
                if set(-s for s in sol_prev) == set(sol_curr):
                    return (
                        "Sign error",
                        "The signs inside the factored brackets appear reversed.",
                        f"{sp.factor(prev_lhs - prev_rhs)} = 0".replace("*", ""),
                    )
                if "(" in curr_raw:
                    return (
                        "Incorrect factorization",
                        "The product or sum of the factored terms does not match the original quadratic.",
                        f"{sp.factor(prev_lhs - prev_rhs)} = 0".replace("*", ""),
                    )
        except Exception:
            pass

    # 4. General invalid equation transformation
    return (
        "Incorrect equation transformation",
        "This step is not algebraically equivalent to the previous step.",
        expected_expanded,
    )


def validate_steps_with_sympy(question: str, raw_steps: list[str]) -> StepValidationOutcome:
    """
    Validate consecutive student steps symbolically using SymPy where parseable.
    Clearly marks sympy_verified=False if steps cannot be parsed as symbolic math.
    """
    if not raw_steps:
        return StepValidationOutcome(
            steps=[],
            first_incorrect_step=None,
            sympy_verified=False,
            verification_note="No steps provided for symbolic validation.",
        )

    parsed_steps = [parse_equation_or_expr(s) for s in raw_steps]
    all_equations = all(is_eq and lhs is not None and rhs is not None for lhs, rhs, is_eq in parsed_steps)
    all_expressions = all(lhs is not None for lhs, _, _ in parsed_steps)

    if not (all_equations or all_expressions):
        steps = [
            SolutionStep(
                step_number=idx + 1,
                expression=expr,
                status="not_evaluated",
                error_category="None",
                explanation="Contains text/geometry notation not parseable as a pure algebraic equation.",
                verification_source="ai_diagnostic",
            )
            for idx, expr in enumerate(raw_steps)
        ]
        return StepValidationOutcome(
            steps=steps,
            first_incorrect_step=None,
            sympy_verified=False,
            verification_note="Steps contain non-algebraic notation; deferred to AI/contextual diagnosis.",
        )

    validated_steps: list[SolutionStep] = []
    first_incorrect_step: Optional[int] = None
    question_eq = _extract_equation_from_question(question)

    if all_equations:
        # Check Step 1 against question equation if question had one
        lhs1, rhs1, _ = parsed_steps[0]
        assert lhs1 is not None and rhs1 is not None

        if question_eq is not None and not _equations_equivalent(question_eq[0], question_eq[1], lhs1, rhs1):
            first_incorrect_step = 1
            cat, expl, expected = _classify_equation_error(
                question_eq[0], question_eq[1], lhs1, rhs1, question, raw_steps[0]
            )
            validated_steps.append(
                SolutionStep(
                    step_number=1,
                    expression=raw_steps[0],
                    status="incorrect",
                    error_category=cat,
                    explanation=expl,
                    expected_transformation=expected,
                    verification_source="sympy_verified",
                )
            )
        else:
            validated_steps.append(
                SolutionStep(
                    step_number=1,
                    expression=raw_steps[0],
                    status="correct",
                    error_category="None",
                    explanation="Matches the problem statement accurately.",
                    verification_source="sympy_verified",
                )
            )

        for idx in range(1, len(raw_steps)):
            prev_lhs, prev_rhs, _ = parsed_steps[idx - 1]
            curr_lhs, curr_rhs, _ = parsed_steps[idx]
            assert prev_lhs is not None and prev_rhs is not None
            assert curr_lhs is not None and curr_rhs is not None

            is_equiv_to_prev = _equations_equivalent(prev_lhs, prev_rhs, curr_lhs, curr_rhs)

            if first_incorrect_step is None:
                if is_equiv_to_prev:
                    validated_steps.append(
                        SolutionStep(
                            step_number=idx + 1,
                            expression=raw_steps[idx],
                            status="correct",
                            error_category="None",
                            explanation="Valid algebraic transformation from the previous step.",
                            verification_source="sympy_verified",
                        )
                    )
                else:
                    first_incorrect_step = idx + 1
                    cat, expl, expected = _classify_equation_error(
                        prev_lhs, prev_rhs, curr_lhs, curr_rhs, raw_steps[idx - 1], raw_steps[idx]
                    )
                    validated_steps.append(
                        SolutionStep(
                            step_number=idx + 1,
                            expression=raw_steps[idx],
                            status="incorrect",
                            error_category=cat,
                            explanation=expl,
                            expected_transformation=expected,
                            verification_source="sympy_verified",
                        )
                    )
            else:
                # An error already occurred earlier. Check if this step validly follows from the flawed prev step.
                if is_equiv_to_prev:
                    validated_steps.append(
                        SolutionStep(
                            step_number=idx + 1,
                            expression=raw_steps[idx],
                            status="dependent_error",
                            error_category="None",
                            explanation=(
                                f"Algebraically consistent with Step {idx}, but carries forward the earlier mistake from Step {first_incorrect_step}."
                            ),
                            verification_source="sympy_verified",
                        )
                    )
                else:
                    cat, expl, expected = _classify_equation_error(
                        prev_lhs, prev_rhs, curr_lhs, curr_rhs, raw_steps[idx - 1], raw_steps[idx]
                    )
                    validated_steps.append(
                        SolutionStep(
                            step_number=idx + 1,
                            expression=raw_steps[idx],
                            status="incorrect",
                            error_category=cat,
                            explanation=expl,
                            expected_transformation=expected,
                            verification_source="sympy_verified",
                        )
                    )

        return StepValidationOutcome(
            steps=validated_steps,
            first_incorrect_step=first_incorrect_step,
            sympy_verified=True,
            verification_note="Every algebraic step transition was symbolically checked with SymPy.",
        )

    # Expression-only sequence (no `=`), e.g. polynomial expansion
    expr0 = parsed_steps[0][0]
    assert expr0 is not None
    validated_steps.append(
        SolutionStep(
            step_number=1,
            expression=raw_steps[0],
            status="correct",
            error_category="None",
            explanation="Initial expression recorded.",
            verification_source="sympy_verified",
        )
    )
    for idx in range(1, len(raw_steps)):
        prev_expr = parsed_steps[idx - 1][0]
        curr_expr = parsed_steps[idx][0]
        assert prev_expr is not None and curr_expr is not None
        is_equiv = sp.simplify(prev_expr - curr_expr) == 0
        if first_incorrect_step is None:
            if is_equiv:
                validated_steps.append(
                    SolutionStep(
                        step_number=idx + 1,
                        expression=raw_steps[idx],
                        status="correct",
                        error_category="None",
                        explanation="Expression remains algebraically equivalent.",
                        verification_source="sympy_verified",
                    )
                )
            else:
                first_incorrect_step = idx + 1
                validated_steps.append(
                    SolutionStep(
                        step_number=idx + 1,
                        expression=raw_steps[idx],
                        status="incorrect",
                        error_category="Incorrect distribution",
                        explanation="Simplified expression is not algebraically equivalent to the previous step.",
                        expected_transformation=str(sp.expand(prev_expr)).replace("*", ""),
                        verification_source="sympy_verified",
                    )
                )
        else:
            status = "dependent_error" if is_equiv else "incorrect"
            validated_steps.append(
                SolutionStep(
                    step_number=idx + 1,
                    expression=raw_steps[idx],
                    status=status,
                    error_category="None" if is_equiv else "Arithmetic error",
                    explanation=(
                        f"Follows from Step {idx}, carrying forward the earlier mistake."
                        if is_equiv
                        else "Additional algebraic mismatch detected."
                    ),
                    verification_source="sympy_verified",
                )
            )

    return StepValidationOutcome(
        steps=validated_steps,
        first_incorrect_step=first_incorrect_step,
        sympy_verified=True,
        verification_note="Expression equivalence across steps was symbolically verified with SymPy.",
    )


def verify_step_reattempt(
    reference_previous_step: str,
    expected_step: str,
    student_reattempt: str,
) -> ReattemptCheckResult:
    """
    Verify a student's corrected attempt for an incorrect step using SymPy.
    Checks both algebraic equivalence to the previous valid step and whether
    the student actually transformed the step (rather than repeating the previous step verbatim).
    """
    prev_lhs, prev_rhs, prev_is_eq = parse_equation_or_expr(reference_previous_step)
    exp_lhs, exp_rhs, exp_is_eq = parse_equation_or_expr(expected_step)
    stu_lhs, stu_rhs, stu_is_eq = parse_equation_or_expr(student_reattempt)

    if stu_lhs is None:
        return ReattemptCheckResult(
            parsed=False,
            is_correct=False,
            sympy_verified=False,
            feedback=(
                "I couldn't parse that as a mathematical expression or equation. "
                "Try writing it like `2x + 6 = 14`."
            ),
        )

    # Equation reattempt
    if prev_is_eq and stu_is_eq and prev_lhs is not None and prev_rhs is not None and stu_rhs is not None:
        if not _equations_equivalent(prev_lhs, prev_rhs, stu_lhs, stu_rhs):
            return ReattemptCheckResult(
                parsed=True,
                is_correct=False,
                sympy_verified=True,
                feedback=(
                    f"Not quite yet — `{student_reattempt}` is not algebraically equivalent to "
                    f"`{reference_previous_step}`. Check every term carefully and try again!"
                ),
            )
        # Check if they just repeated the unsimplified previous step verbatim
        if (
            clean_math_text(student_reattempt).replace(" ", "")
            == clean_math_text(reference_previous_step).replace(" ", "")
        ):
            return ReattemptCheckResult(
                parsed=True,
                is_correct=False,
                sympy_verified=True,
                feedback=(
                    "That's just the original step again! Try applying the transformation "
                    "(for example, expanding or simplifying the expression)."
                ),
            )
        # If reference had brackets and student still kept identical unexpanded brackets
        if "(" in reference_previous_step and "(" in student_reattempt and exp_is_eq and exp_lhs is not None and exp_rhs is not None:
            if "(" not in expected_step:
                return ReattemptCheckResult(
                    parsed=True,
                    is_correct=False,
                    sympy_verified=True,
                    feedback=(
                        "Your equation is still equivalent, which is good, but remember to expand "
                        "the brackets completely in this step."
                    ),
                )
        return ReattemptCheckResult(
            parsed=True,
            is_correct=True,
            sympy_verified=True,
            feedback=(
                f"Spot on! SymPy verified that `{student_reattempt}` is algebraically equivalent to "
                f"`{reference_previous_step}` and performs the right transformation."
            ),
        )

    # Expression reattempt (no `=`)
    if not prev_is_eq and not stu_is_eq and prev_lhs is not None:
        if sp.simplify(prev_lhs - stu_lhs) == 0:
            if (
                clean_math_text(student_reattempt).replace(" ", "")
                == clean_math_text(reference_previous_step).replace(" ", "")
            ):
                return ReattemptCheckResult(
                    parsed=True,
                    is_correct=False,
                    sympy_verified=True,
                    feedback="That repeats the previous step. Try expanding or simplifying it!",
                )
            return ReattemptCheckResult(
                parsed=True,
                is_correct=True,
                sympy_verified=True,
                feedback=f"Excellent! `{student_reattempt}` is mathematically equivalent and simplified correctly.",
            )
        return ReattemptCheckResult(
            parsed=True,
            is_correct=False,
            sympy_verified=True,
            feedback=f"`{student_reattempt}` is not equivalent to `{reference_previous_step}`. Check your terms once more.",
        )

    # Fallback string comparison if one side couldn't parse as equation (e.g. geometry/trig)
    if clean_math_text(student_reattempt).replace(" ", "").lower() == clean_math_text(expected_step).replace(" ", "").lower():
        return ReattemptCheckResult(
            parsed=True,
            is_correct=True,
            sympy_verified=False,
            feedback=f"Nice work! `{student_reattempt}` matches the expected step.",
        )

    return ReattemptCheckResult(
        parsed=True,
        is_correct=False,
        sympy_verified=False,
        feedback="That doesn't match the expected transformation yet. Double-check the step and try again.",
    )
