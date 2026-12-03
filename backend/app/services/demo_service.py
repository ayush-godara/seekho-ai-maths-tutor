from dataclasses import dataclass
from typing import Optional

from app.schemas.analysis import (
    AnalysisResult,
    ErrorCategory,
    MistakeDetail,
    ProcessingStage,
    ProgressiveHints,
    SolutionStep,
)
from app.schemas.demo import DemoScenarioDetail, DemoScenarioSummary, SimulatedTurn


@dataclass
class DemoScenarioData:
    id: str
    title: str
    topic: str
    difficulty: str
    question: str
    steps_raw: list[str]
    step_statuses: list[str]
    step_explanations: list[str]
    first_incorrect_step: int
    correct_step: str
    error_category: ErrorCategory
    exact_error: str
    why_reasoning_is_incorrect: str
    underlying_concept: str
    visual_breakdown: list[str]
    initial_teacher_message: str
    hints: ProgressiveHints
    understanding_keywords: list[str]
    full_worked_solution: list[str]
    quick_learner_script: list[SimulatedTurn]
    struggling_learner_script: list[SimulatedTurn]
    featured: bool = False


DEMO_SCENARIOS: dict[str, DemoScenarioData] = {
    "linear_distributive": DemoScenarioData(
        id="linear_distributive",
        title="Distributive Property in Linear Equations",
        topic="Linear Equations",
        difficulty="Class 10 Foundation",
        featured=True,
        question="Solve for x: 2(x + 3) = 14",
        steps_raw=[
            "2(x + 3) = 14",
            "2x + 3 = 14",
            "2x = 11",
            "x = 5.5",
        ],
        step_statuses=["correct", "incorrect", "dependent_error", "dependent_error"],
        step_explanations=[
            "Original equation copied accurately.",
            "Multiplied 2 by x, but left +3 unmultiplied inside the bracket.",
            "Subtracted 3 from both sides validly, carrying forward the Step 2 error.",
            "Divided both sides by 2 validly, carrying forward the Step 2 error.",
        ],
        first_incorrect_step=2,
        correct_step="2x + 6 = 14",
        error_category="Incorrect distribution",
        exact_error="2(x + 3) was expanded as 2x + 3 instead of 2x + 6.",
        why_reasoning_is_incorrect=(
            "The factor 2 outside the bracket multiplies the entire grouped quantity (x + 3), "
            "not just the first term x."
        ),
        underlying_concept="Distributive Property of Multiplication over Addition: a(b + c) = ab + ac",
        visual_breakdown=[
            "2(x + 3) means TWO groups of (x + 3): (x + 3) + (x + 3)",
            "Arrow 1: 2 × x = 2x",
            "Arrow 2: 2 × (+3) = +6  (missed in Step 2!)",
            "Combined: 2x + 6 = 14",
        ],
        initial_teacher_message=(
            "I noticed something interesting in your second step (`2x + 3 = 14`). "
            "You multiplied 2 by x, which gave 2x — nice start! "
            "But what happened to the 3 inside the bracket?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge=(
                "When a number sits right outside a bracket like `2(x + 3)`, "
                "should it multiply only the first term, or every term inside the bracket?"
            ),
            level_2_conceptual_clue=(
                "Remember the distributive property: `a(b + c) = ab + ac`. "
                "The 2 outside `(x + 3)` needs to visit both `x` AND `+3`."
            ),
            level_3_guided_example=(
                "Let's try a simpler example together first: think of `3(a + 2)` as 3 bags, "
                "each holding `a` and `2`. Altogether you have `3×a + 3×2 = 3a + 6`. "
                "Now look at `2(x + 3)` in your question — what do you get when 2 multiplies both `x` and `3`?"
            ),
            level_4_partial_guidance=(
                "You already got the first part right: `2 × x = 2x`. "
                "Now replace the `?` in `2x + ? = 14` by multiplying `2 × 3`."
            ),
            level_5_clear_explanation=(
                "In `2(x + 3)`, multiplying 2 by each term gives `2×x = 2x` and `2×3 = 6`, "
                "so the left side becomes `2x + 6`. Try rewriting Step 2 using this correction."
            ),
        ),
        understanding_keywords=[
            "6",
            "multiply",
            "both",
            "each",
            "every",
            "distribute",
            "2x + 6",
            "2x+6",
            "forgot",
            "3 by 2",
            "2*3",
            "2 times 3",
        ],
        full_worked_solution=[
            "Step 1: 2(x + 3) = 14",
            "Step 2: 2x + 6 = 14   [Distribute 2 to both x and 3: 2×x + 2×3]",
            "Step 3: 2x = 14 - 6 = 8   [Subtract 6 from both sides]",
            "Step 4: x = 8 / 2 = 4   [Divide both sides by 2]",
            "Check: 2(4 + 3) = 2(7) = 14 ✓",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Oh! I forgot to multiply 2 by 3, so it should be 2x + 6 instead of 2x + 3.",
                expected_adaptation="Recognizes insight immediately without over-explaining and prompts Step 2 retry.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="2x + 6 = 14",
                expected_adaptation="Verifies corrected step via SymPy and invites final reflection.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="When expanding brackets, I must multiply the outside number by every term inside.",
                expected_adaptation="Confirms conceptual mastery and completes the session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="I don't understand. Isn't 3 just a constant so it stays 3?",
                expected_adaptation="Detects misconception & confusion, advances to Hint Level 2 (Conceptual Clue).",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="Still confused, why does 2 change the 3?",
                expected_adaptation="Switches to simpler language and gives concrete Level 3 Guided Example `3(a + 2) = 3a + 6`.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Wait... so in 2(x + 3), 2 times 3 gives 6? So 2x + 6?",
                expected_adaptation="Recognizes breakthrough, praises student, and invites them to submit the corrected Step 2.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="2x + 6 = 14",
                expected_adaptation="SymPy verifies `2x + 6 = 14` and prompts brief reflection.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Everything inside the bracket gets multiplied by the number outside.",
                expected_adaptation="Marks concept mastered and saves learning progress.",
                action_type="reflect",
            ),
        ],
    ),
    "quadratic_factoring_sign": DemoScenarioData(
        id="quadratic_factoring_sign",
        title="Middle-Term Splitting & Factor Signs",
        topic="Quadratic Equations",
        difficulty="Class 10 Standard",
        question="Solve by factorization: x^2 - 5x + 6 = 0",
        steps_raw=[
            "x^2 - 5x + 6 = 0",
            "x^2 - 2x - 3x + 6 = 0",
            "(x + 2)(x + 3) = 0",
            "x = -2 or x = -3",
        ],
        step_statuses=["correct", "correct", "incorrect", "dependent_error"],
        step_explanations=[
            "Original quadratic equation stated correctly.",
            "Middle term -5x split correctly into -2x - 3x since (-2)×(-3) = +6.",
            "Factor signs flipped: wrote (x + 2)(x + 3) instead of (x - 2)(x - 3).",
            "Solved roots correctly from the flawed Step 3 factors.",
        ],
        first_incorrect_step=3,
        correct_step="(x - 2)(x - 3) = 0",
        error_category="Sign error",
        exact_error="Factored x^2 - 2x - 3x + 6 as (x + 2)(x + 3) instead of (x - 2)(x - 3).",
        why_reasoning_is_incorrect=(
            "Because both split terms (-2x and -3x) are negative and +6 = (-2)(-3), "
            "grouping gives x(x - 2) - 3(x - 2), keeping minus signs inside both brackets."
        ),
        underlying_concept="Factoring quadratics by grouping: watching negative common factors",
        visual_breakdown=[
            "Group 1: x^2 - 2x = x(x - 2)",
            "Group 2: -3x + 6 = -3(x - 2)   [Note: (-3) × (-2) = +6]",
            "Common factor: (x - 2)(x - 3) = 0",
            "Quick check: (x + 2)(x + 3) expands to x^2 + 5x + 6, not -5x!",
        ],
        initial_teacher_message=(
            "Great job splitting `-5x` into `-2x - 3x` in Step 2! "
            "Take a closer look at Step 3 (`(x + 2)(x + 3) = 0`): if you multiply `(x + 2)(x + 3)` back out, "
            "what sign will the `5x` term have?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="Try expanding `(x + 2)(x + 3)` mentally — does it give `-5x` or `+5x`?",
            level_2_conceptual_clue=(
                "In Step 2 you have `x(x - 2) - 3(x - 2)`. Notice that pulling `-3` out of `+6` leaves `-2`, not `+2`."
            ),
            level_3_guided_example=(
                "Compare with a simpler check: `(x - 1)(x - 4) = x^2 - 5x + 4`, whereas `(x + 1)(x + 4) = x^2 + 5x + 4`. "
                "When the product is positive (`+6`) and sum is negative (`-5`), what signs must both numbers in the brackets have?"
            ),
            level_4_partial_guidance=(
                "Factor by grouping step-by-step: `x(x - 2) - 3( ? ) = 0`. Both brackets must match `(x - 2)`."
            ),
            level_5_clear_explanation=(
                "`x^2 - 2x - 3x + 6` factors as `x(x - 2) - 3(x - 2) = (x - 2)(x - 3) = 0`. "
                "Try writing the corrected Step 3."
            ),
        ),
        understanding_keywords=["minus", "negative", "+5x", "x - 2", "x-2", "x - 3", "x-3", "sign", "-2", "-3"],
        full_worked_solution=[
            "Step 1: x^2 - 5x + 6 = 0",
            "Step 2: x^2 - 2x - 3x + 6 = 0",
            "Step 3: x(x - 2) - 3(x - 2) = 0  =>  (x - 2)(x - 3) = 0",
            "Step 4: x = 2 or x = 3",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Expanding (x + 2)(x + 3) gives +5x, so both signs should be minus: (x - 2)(x - 3).",
                expected_adaptation="Confirms quick understanding and asks student to submit corrected Step 3.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="(x - 2)(x - 3) = 0",
                expected_adaptation="SymPy verifies equivalence with `x^2 - 5x + 6 = 0`.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="When the middle term is negative and constant is positive, both factors have minus signs.",
                expected_adaptation="Completes session with reflection recorded.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="I thought because 6 is positive, both signs should be plus.",
                expected_adaptation="Explains why positive product can come from two negatives.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="I am still confused about pulling out -3 from +6.",
                expected_adaptation="Shows concrete grouping example and sign check.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh! (-3) times (-2) equals +6, so the bracket is (x - 2) and (x - 3)!",
                expected_adaptation="Affirms understanding and prompts Step 3 retry.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="(x - 2)(x - 3) = 0",
                expected_adaptation="Verifies Step 3 via SymPy.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Always multiply factors back mentally to verify the middle term sign.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "polynomial_binomial_square": DemoScenarioData(
        id="polynomial_binomial_square",
        title="Squaring a Binomial Identity",
        topic="Polynomials",
        difficulty="Class 10 Foundation",
        question="Expand the polynomial: (x + 3)^2",
        steps_raw=[
            "(x + 3)^2",
            "x^2 + 3^2",
            "x^2 + 9",
        ],
        step_statuses=["correct", "incorrect", "dependent_error"],
        step_explanations=[
            "Initial expression copied accurately.",
            "Distributed the exponent across addition and omitted the middle 2ab term.",
            "Evaluated 3^2 correctly, carrying forward the missing middle term.",
        ],
        first_incorrect_step=2,
        correct_step="x^2 + 6x + 9",
        error_category="Formula misunderstanding",
        exact_error="Expanded (x + 3)^2 as x^2 + 3^2, dropping the cross-term 2(x)(3) = 6x.",
        why_reasoning_is_incorrect=(
            "Exponents do not distribute over addition: (a + b)^2 means (a + b)(a + b), "
            "which creates two cross-products ab + ba = 2ab."
        ),
        underlying_concept="Algebraic Identity: (a + b)^2 = a^2 + 2ab + b^2",
        visual_breakdown=[
            "(x + 3)^2 = (x + 3)(x + 3)",
            "Area of square with side (x + 3) has 4 regions: x^2, 3x, 3x, and 9",
            "Missing middle area: 3x + 3x = 6x",
            "Full expansion: x^2 + 6x + 9",
        ],
        initial_teacher_message=(
            "In Step 2 you wrote `x^2 + 3^2`. Let's test that with a quick number: "
            "if `x = 1`, what is `(1 + 3)^2` compared to `1^2 + 3^2`?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="Try plugging `x = 1` into `(x + 3)^2` vs `x^2 + 9`. Why aren't they equal?",
            level_2_conceptual_clue=(
                "Squaring means multiplying the expression by itself: `(x + 3)(x + 3)`. "
                "Don't forget the middle `2ab` term in `(a + b)^2 = a^2 + 2ab + b^2`."
            ),
            level_3_guided_example=(
                "Try `(10 + 2)^2 = 12^2 = 144`. Notice `10^2 + 2^2 = 104`, which is missing `2 × 10 × 2 = 40`! "
                "What middle term is missing in `(x + 3)^2`?"
            ),
            level_4_partial_guidance="Using `(a + b)^2 = a^2 + 2ab + b^2` with `a = x` and `b = 3`, find `2 × x × 3`.",
            level_5_clear_explanation="`x^2 + 2(x)(3) + 3^2 = x^2 + 6x + 9`. Try rewriting Step 2 with all three terms.",
        ),
        understanding_keywords=["6x", "2ab", "middle", "(x+3)(x+3)", "16", "10", "cross", "2*x*3"],
        full_worked_solution=[
            "Step 1: (x + 3)^2 = (x + 3)(x + 3)",
            "Step 2: x^2 + 2(x)(3) + 3^2",
            "Step 3: x^2 + 6x + 9",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="(1+3)^2 is 16, not 10! I missed the 2ab term which is 6x.",
                expected_adaptation="Confirms insight immediately and prompts Step 2 rewrite.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="x^2 + 6x + 9",
                expected_adaptation="SymPy verifies equivalence with `(x + 3)^2`.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Powers don't distribute over +; (a+b)^2 always includes +2ab.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="I don't get why (x + 3)^2 isn't just squaring x and squaring 3.",
                expected_adaptation="Explains via `(x+3)(x+3)` and Hint Level 2.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="Still lost, where does 6x come from?",
                expected_adaptation="Uses concrete numeric square `12^2 = (10+2)^2` example.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh! 2 times x times 3 gives 6x, so it's x^2 + 6x + 9.",
                expected_adaptation="Praises breakthrough and asks to submit corrected step.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="x^2 + 6x + 9",
                expected_adaptation="Verifies via SymPy.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="(a+b)^2 equals a^2 + 2ab + b^2, never just a^2 + b^2.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "ap_nth_term": DemoScenarioData(
        id="ap_nth_term",
        title="nth Term of an Arithmetic Progression",
        topic="Arithmetic Progression",
        difficulty="Class 10 Standard",
        question="Find the 10th term of the AP: 2, 5, 8, 11, ...",
        steps_raw=[
            "a = 2, d = 3, n = 10",
            "a_10 = a + n*d",
            "a_10 = 2 + 10*3",
            "a_10 = 32",
        ],
        step_statuses=["correct", "incorrect", "dependent_error", "dependent_error"],
        step_explanations=[
            "Identified first term a = 2, common difference d = 3, and n = 10 correctly.",
            "Used n*d instead of (n - 1)*d in the AP nth-term formula.",
            "Substituted values into the flawed formula.",
            "Computed 2 + 30 = 32 consistently with Step 2.",
        ],
        first_incorrect_step=2,
        correct_step="a_10 = a + (n - 1)*d",
        error_category="Formula misunderstanding",
        exact_error="Used a_n = a + n*d instead of a_n = a + (n - 1)*d.",
        why_reasoning_is_incorrect=(
            "To reach the 10th term from the 1st term, you only take 9 jumps of size d, not 10 jumps."
        ),
        underlying_concept="AP nth term formula: a_n = a + (n - 1)d",
        visual_breakdown=[
            "1st term (a_1): 2  (0 jumps)",
            "2nd term (a_2): 2 + 1×3 = 5  (1 jump)",
            "3rd term (a_3): 2 + 2×3 = 8  (2 jumps)",
            "10th term (a_10): 2 + 9×3 = 29  (9 jumps, i.e., n - 1)",
        ],
        initial_teacher_message=(
            "You nailed `a = 2`, `d = 3`, and `n = 10` in Step 1! "
            "Look at Step 2 (`a_10 = a + n*d`): if you test `n = 1` (the 1st term), what would `a + 1*d` give you?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="Check what `a + n*d` gives when `n = 1` — should the 1st term be `2` or `2 + 3 = 5`?",
            level_2_conceptual_clue="Count the gaps between terms: to get from term 1 to term 10, how many steps of `d` do you take?",
            level_3_guided_example=(
                "Look at the 3rd term in `2, 5, 8`: it's `2 + 2×3 = 8` (2 jumps, not 3!). "
                "So for the 10th term, how many jumps of `d` do we add to `a`?"
            ),
            level_4_partial_guidance="Replace `n` with `(n - 1)` in `a_10 = a + ? * d`.",
            level_5_clear_explanation="The AP formula is `a_n = a + (n - 1)d`, so `a_10 = 2 + (10 - 1)*3`.",
        ),
        understanding_keywords=["n - 1", "n-1", "9", "nine", "jumps", "5", "first term", "2 + 9*3"],
        full_worked_solution=[
            "Step 1: a = 2, d = 5 - 2 = 3, n = 10",
            "Step 2: a_10 = a + (n - 1)d",
            "Step 3: a_10 = 2 + (10 - 1)(3) = 2 + 27",
            "Step 4: a_10 = 29",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="At n=1 it would give 5 instead of 2! So it must be (n - 1)*d, meaning 9 jumps.",
                expected_adaptation="Praises test-at-n=1 check and prompts Step 2 correction.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="a_10 = a + (n - 1)*d",
                expected_adaptation="Validates formula correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="The nth term takes (n - 1) differences from the first term.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Why isn't the 10th term just 10 times d added to a?",
                expected_adaptation="Moves to gap-counting conceptual clue.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="I still don't see why it's 9 instead of 10.",
                expected_adaptation="Gives concrete 3rd-term jump example.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh, from term 1 to term 10 there are 9 jumps, so (n - 1)*d!",
                expected_adaptation="Confirms understanding and asks for corrected Step 2.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="a_10 = a + (n - 1)*d",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Always subtract 1 from n because the first term already starts at a.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "trig_identity_values": DemoScenarioData(
        id="trig_identity_values",
        title="Squaring Trigonometric Ratios",
        topic="Trigonometry",
        difficulty="Class 10 Standard",
        question="Evaluate: sin^2(30°) + cos^2(30°) + tan(45°)",
        steps_raw=[
            "sin(30°) = 1/2, cos(30°) = sqrt(3)/2, tan(45°) = 1",
            "(1/2)^2 + (sqrt(3)/2)^2 + 1",
            "1/2 + 3/4 + 1",
            "9/4",
        ],
        step_statuses=["correct", "correct", "incorrect", "dependent_error"],
        step_explanations=[
            "Standard trigonometric values recalled accurately.",
            "Substituted values into the expression correctly.",
            "Evaluated (1/2)^2 as 1/2 instead of 1/4.",
            "Added fractions accurately based on the flawed 1/2 in Step 3.",
        ],
        first_incorrect_step=3,
        correct_step="1/4 + 3/4 + 1",
        error_category="Arithmetic error",
        exact_error="Computed (1/2)^2 as 1/2 instead of 1/4.",
        why_reasoning_is_incorrect=(
            "When squaring a fraction (a/b)^2, BOTH the numerator and the denominator must be squared: 1^2 / 2^2 = 1/4."
        ),
        underlying_concept="Squaring fractions & Fundamental identity sin^2(θ) + cos^2(θ) = 1",
        visual_breakdown=[
            "(1/2)^2 = (1/2) × (1/2) = 1/4",
            "(sqrt(3)/2)^2 = 3/4",
            "Check with identity: 1/4 + 3/4 = 4/4 = 1 = sin^2(30°) + cos^2(30°)",
        ],
        initial_teacher_message=(
            "Your trig values in Step 1 are spot on! Now check Step 3 (`1/2 + 3/4 + 1`): "
            "look closely at how `(1/2)^2` became `1/2` — what happens when you square the bottom number `2` as well?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="What is `(1/2) × (1/2)`? Does the denominator stay 2?",
            level_2_conceptual_clue="When squaring a fraction `(a/b)^2`, square both top and bottom: `1^2 / 2^2`.",
            level_3_guided_example="Just like `(sqrt(3)/2)^2` gave `3/4` (denominator became `2^2 = 4`), what should `(1/2)^2` become?",
            level_4_partial_guidance="Keep `3/4 + 1` as is, and replace `1/2` with `1^2 / 2^2 = ?`.",
            level_5_clear_explanation="`(1/2)^2 = 1/4`, so Step 3 becomes `1/4 + 3/4 + 1`.",
        ),
        understanding_keywords=["1/4", "quarter", "2^2", "4", "denominator", "both", "square"],
        full_worked_solution=[
            "Step 1: sin(30°) = 1/2, cos(30°) = sqrt(3)/2, tan(45°) = 1",
            "Step 2: (1/2)^2 + (sqrt(3)/2)^2 + 1",
            "Step 3: 1/4 + 3/4 + 1",
            "Step 4: 1 + 1 = 2",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Oops, 2^2 is 4 so (1/2)^2 is 1/4, which makes 1/4 + 3/4 = 1!",
                expected_adaptation="Confirms insight and prompts Step 3 correction.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="1/4 + 3/4 + 1",
                expected_adaptation="SymPy verifies `1/4 + 3/4 + 1` equals `(1/2)^2 + (sqrt(3)/2)^2 + 1`.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Square both numerator and denominator of a fraction, and sin^2 + cos^2 always equals 1.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Wait, isn't 1 squared just 1 so it stays 1/2?",
                expected_adaptation="Reminds to square denominator too.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="I'm still confused, why did 3/4 have 4 on the bottom?",
                expected_adaptation="Compares `(sqrt(3)/2)^2 = 3/4` directly to `(1/2)^2`.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh! 2 squared is 4, so (1/2)^2 is 1/4.",
                expected_adaptation="Confirms and asks for corrected Step 3.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="1/4 + 3/4 + 1",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Both top and bottom of a fraction get squared.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "coord_distance_formula": DemoScenarioData(
        id="coord_distance_formula",
        title="Distance Formula Sign Accuracy",
        topic="Coordinate Geometry",
        difficulty="Class 10 Foundation",
        question="Find the distance between points A(2, 3) and B(5, 7).",
        steps_raw=[
            "d = sqrt((x2 - x1)^2 + (y2 - y1)^2)",
            "d = sqrt((5 - 2)^2 - (7 - 3)^2)",
            "d = sqrt(9 - 16)",
            "d = sqrt(-7)",
        ],
        step_statuses=["correct", "incorrect", "dependent_error", "dependent_error"],
        step_explanations=[
            "Distance formula stated accurately.",
            "Replaced '+' between squared differences with '-' in substitution.",
            "Evaluated 3^2 and 4^2 correctly, carrying forward the '-' sign error.",
            "Subtracted 16 from 9 consistently with Step 3.",
        ],
        first_incorrect_step=2,
        correct_step="d = sqrt((5 - 2)^2 + (7 - 3)^2)",
        error_category="Sign error",
        exact_error="Used subtraction between `(5 - 2)^2` and `(7 - 3)^2` instead of addition.",
        why_reasoning_is_incorrect=(
            "The distance formula comes from Pythagoras' theorem (hypotenuse^2 = base^2 + height^2), "
            "so the squared differences must always be ADDED."
        ),
        underlying_concept="Distance Formula / Pythagoras Theorem: d = sqrt((x2 - x1)^2 + (y2 - y1)^2)",
        visual_breakdown=[
            "Horizontal change Δx = 5 - 2 = 3",
            "Vertical change Δy = 7 - 3 = 4",
            "By Pythagoras: d^2 = 3^2 + 4^2 = 9 + 16 = 25, so d = 5",
        ],
        initial_teacher_message=(
            "Look at Step 1 vs Step 2: you wrote the distance formula correctly with a `+` sign, "
            "then in Step 2 you ended up with `sqrt(-7)`. Can a real distance ever be the square root of a negative number?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="Compare the sign between the two squared brackets in Step 1 and Step 2.",
            level_2_conceptual_clue="Think of Pythagoras' theorem: `c^2 = a^2 + b^2`. Should the two squares be added or subtracted?",
            level_3_guided_example="With legs `3` and `4` of a right triangle, `3^2 + 4^2 = 9 + 16 = 25`, giving `sqrt(25) = 5`.",
            level_4_partial_guidance="Change only the sign between `(5 - 2)^2` and `(7 - 3)^2` in Step 2.",
            level_5_clear_explanation="Step 2 should be `d = sqrt((5 - 2)^2 + (7 - 3)^2)`.",
        ),
        understanding_keywords=["plus", "+", "add", "pythagoras", "9 + 16", "positive"],
        full_worked_solution=[
            "Step 1: d = sqrt((x2 - x1)^2 + (y2 - y1)^2)",
            "Step 2: d = sqrt((5 - 2)^2 + (7 - 3)^2)",
            "Step 3: d = sqrt(3^2 + 4^2) = sqrt(9 + 16)",
            "Step 4: d = sqrt(25) = 5 units",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="I accidentally wrote a minus instead of a plus between the two squares!",
                expected_adaptation="Confirms quick catch and asks for Step 2 fix.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="d = sqrt((5 - 2)^2 + (7 - 3)^2)",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Distance uses Pythagoras, so squared x and y changes are always added.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Wait, I subtracted inside the brackets, shouldn't it be minus between them too?",
                expected_adaptation="Clarifies subtraction inside vs addition between squares.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="I'm still confused why it's + between them.",
                expected_adaptation="Shows 3-4-5 right triangle example.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Got it, it's addition between the squares so 9 + 16 = 25!",
                expected_adaptation="Praises and asks for Step 2 retry.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="d = sqrt((5 - 2)^2 + (7 - 3)^2)",
                expected_adaptation="Verifies Step 2.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Subtract coordinates inside, then add the squares.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "triangles_bpt_ratio": DemoScenarioData(
        id="triangles_bpt_ratio",
        title="Basic Proportionality Theorem (Thales Theorem)",
        topic="Triangles",
        difficulty="Class 10 Standard",
        question="In triangle ABC, DE || BC. If AD = 3 cm, DB = 6 cm, and AE = 4 cm, find AC.",
        steps_raw=[
            "By BPT (since DE || BC): AD / DB = AE / EC",
            "3 / 6 = 4 / EC",
            "EC = 8 cm",
            "Therefore AC = EC = 8 cm",
        ],
        step_statuses=["correct", "correct", "correct", "incorrect"],
        step_explanations=[
            "Correctly applied Basic Proportionality Theorem.",
            "Substituted AD, DB, and AE accurately.",
            "Solved proportion 3/6 = 4/EC correctly to get EC = 8 cm.",
            "Answered EC instead of full side AC = AE + EC.",
        ],
        first_incorrect_step=4,
        correct_step="AC = AE + EC = 4 + 8 = 12 cm",
        error_category="Missing operation",
        exact_error="Set AC = EC = 8 cm without adding AE = 4 cm.",
        why_reasoning_is_incorrect=(
            "BPT with AD/DB = AE/EC finds the lower segment EC, whereas the question asks for the entire side AC."
        ),
        underlying_concept="Basic Proportionality Theorem & Segment Addition (AC = AE + EC)",
        visual_breakdown=[
            "Point E lies between A and C on side AC",
            "AE = 4 cm (given) and EC = 8 cm (found)",
            "Full side AC = AE + EC = 4 + 8 = 12 cm",
        ],
        initial_teacher_message=(
            "Everything up to `EC = 8 cm` in Step 3 is completely right! "
            "Before stopping at Step 4, re-read what the question asks for: did it ask for `EC`, or for the whole side `AC`?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="Look at side AC of the triangle — point E sits in the middle of A and C. What two segments make up AC?",
            level_2_conceptual_clue="You already found `EC = 8 cm`, and the question gave `AE = 4 cm`. How do you combine them to get `AC`?",
            level_3_guided_example="On the other side AB, `AD = 3` and `DB = 6`, so `AB = 3 + 6 = 9`. Use that same idea on side AC.",
            level_4_partial_guidance="Finish `AC = AE + EC = 4 + ?`.",
            level_5_clear_explanation="Since E lies on AC, `AC = AE + EC = 4 + 8 = 12 cm`.",
        ),
        understanding_keywords=["ae + ec", "4 + 8", "12", "add", "whole", "entire"],
        full_worked_solution=[
            "Step 1: By BPT, AD / DB = AE / EC",
            "Step 2: 3 / 6 = 4 / EC",
            "Step 3: EC = 8 cm",
            "Step 4: AC = AE + EC = 4 + 8 = 12 cm",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Oh! It asked for AC, so I need to add AE + EC = 4 + 8 = 12 cm.",
                expected_adaptation="Confirms quick realization and prompts Step 4 rewrite.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="AC = AE + EC = 12 cm",
                expected_adaptation="Confirms corrected Step 4.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Always check whether the question asks for a segment or the full side.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="Isn't EC the answer from the BPT formula?",
                expected_adaptation="Clarifies what segment BPT solves vs what question asked.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="I'm confused how AE and EC relate to AC.",
                expected_adaptation="Compares with AB = AD + DB.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh, AC = AE + EC = 4 + 8 = 12 cm!",
                expected_adaptation="Affirms and asks for corrected Step 4.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="AC = 4 + 8 = 12 cm",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Add the two parts of the side when finding the total length.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
    "stats_mean_midpoint": DemoScenarioData(
        id="stats_mean_midpoint",
        title="Grouped Data Mean (Direct Method)",
        topic="Statistics",
        difficulty="Class 10 Standard",
        question="Find the mean of grouped data: Class 0-10 (frequency 2), Class 10-20 (frequency 3).",
        steps_raw=[
            "Class marks x_i = 5 and 15",
            "Sum of f_i * x_i = 2*5 + 3*15 = 55",
            "Mean = 55 / 2",
            "Mean = 27.5",
        ],
        step_statuses=["correct", "correct", "incorrect", "dependent_error"],
        step_explanations=[
            "Class marks (midpoints) calculated accurately: (0+10)/2=5 and (10+20)/2=15.",
            "Sum of frequency × class mark computed accurately: 10 + 45 = 55.",
            "Divided by 2 (number of classes) instead of total frequency (2 + 3 = 5).",
            "Evaluated 55 / 2 accurately, carrying forward the wrong denominator.",
        ],
        first_incorrect_step=3,
        correct_step="Mean = 55 / (2 + 3) = 11",
        error_category="Conceptual misunderstanding",
        exact_error="Divided Σ(f_i × x_i) by 2 (number of class intervals) instead of Σf_i = 5.",
        why_reasoning_is_incorrect=(
            "There are 2 + 3 = 5 total observations in the dataset, not 2; "
            "notice 27.5 isn't even inside the 0–20 range!"
        ),
        underlying_concept="Mean of Grouped Data: x̄ = Σ(f_i · x_i) / Σf_i",
        visual_breakdown=[
            "Total observations Σf_i = 2 + 3 = 5",
            "Total value Σ(f_i · x_i) = 55",
            "Sanity check: Mean MUST lie between 0 and 20! 55 / 5 = 11 ✓",
        ],
        initial_teacher_message=(
            "Your class marks and `55` in Step 2 are completely correct! "
            "Look at Step 4: you got a mean of `27.5`, even though all data values are between `0` and `20`. "
            "What did you divide `55` by in Step 3?"
        ),
        hints=ProgressiveHints(
            level_1_gentle_nudge="In `Mean = Σ(f_i x_i) / Σf_i`, does `Σf_i` mean number of rows, or sum of frequencies?",
            level_2_conceptual_clue="You have 2 students in `0-10` and 3 students in `10-20`. How many total students is that?",
            level_3_guided_example="If 2 kids score 5 and 3 kids score 15, there are 5 kids total — so you divide 55 by 5, not 2!",
            level_4_partial_guidance="Replace the denominator `2` in `Mean = 55 / ?` with `2 + 3`.",
            level_5_clear_explanation="Divide by total frequency `2 + 3 = 5`: `Mean = 55 / 5 = 11`.",
        ),
        understanding_keywords=["5", "2 + 3", "frequency", "frequencies", "total", "11"],
        full_worked_solution=[
            "Step 1: Class marks x_1 = 5, x_2 = 15",
            "Step 2: Σ(f_i · x_i) = 2(5) + 3(15) = 55",
            "Step 3: Σf_i = 2 + 3 = 5, so Mean = 55 / 5",
            "Step 4: Mean = 11",
        ],
        quick_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="27.5 is outside 0-20! I divided by 2 rows instead of total frequency 2+3=5.",
                expected_adaptation="Confirms quick sanity-check insight and prompts Step 3 correction.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="Mean = 55 / 5 = 11",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Mean of grouped data always divides by sum of frequencies Σf_i, and must fall inside the data range.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
        struggling_learner_script=[
            SimulatedTurn(
                turn_number=1,
                student_message="There are 2 class intervals, so shouldn't I divide by 2?",
                expected_adaptation="Explains why frequencies represent counts of items.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=2,
                student_message="Still not sure why 2 is wrong.",
                expected_adaptation="Uses concrete '2 kids + 3 kids = 5 kids' example.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=3,
                student_message="Oh! There are 5 total observations, so 55 divided by 5 is 11!",
                expected_adaptation="Praises and invites Step 3 retry.",
                action_type="respond",
            ),
            SimulatedTurn(
                turn_number=4,
                student_message="Mean = 55 / 5",
                expected_adaptation="Verifies correction.",
                action_type="reattempt",
            ),
            SimulatedTurn(
                turn_number=5,
                student_message="Divide by the total of all frequencies, not the number of classes.",
                expected_adaptation="Completes session.",
                action_type="reflect",
            ),
        ],
    ),
}


def list_demo_scenarios() -> list[DemoScenarioSummary]:
    return [
        DemoScenarioSummary(
            id=s.id,
            title=s.title,
            topic=s.topic,
            difficulty=s.difficulty,
            question=s.question,
            student_attempt_preview=s.steps_raw,
            error_category=s.error_category,
            featured=s.featured,
            has_persona_scripts=True,
        )
        for s in DEMO_SCENARIOS.values()
    ]


def get_demo_scenario_detail(scenario_id: str) -> Optional[DemoScenarioDetail]:
    s = DEMO_SCENARIOS.get(scenario_id)
    if not s:
        return None
    return DemoScenarioDetail(
        id=s.id,
        title=s.title,
        topic=s.topic,
        difficulty=s.difficulty,
        question=s.question,
        student_attempt_preview=s.steps_raw,
        error_category=s.error_category,
        featured=s.featured,
        has_persona_scripts=True,
        first_incorrect_step=s.first_incorrect_step,
        correct_step=s.correct_step,
        conceptual_explanation=s.why_reasoning_is_incorrect,
        quick_learner_script=s.quick_learner_script,
        struggling_learner_script=s.struggling_learner_script,
    )


def build_demo_analysis(scenario_id: str, session_id: str) -> AnalysisResult:
    s = DEMO_SCENARIOS.get(scenario_id)
    if not s:
        raise ValueError(f"Unknown demo scenario '{scenario_id}'.")

    from app.services.math_validator import validate_steps_with_sympy

    sympy_check = validate_steps_with_sympy(s.question, s.steps_raw)
    steps: list[SolutionStep] = []
    for idx, expr in enumerate(s.steps_raw):
        step_num = idx + 1
        sympy_step = sympy_check.steps[idx] if idx < len(sympy_check.steps) else None
        status = s.step_statuses[idx]
        steps.append(
            SolutionStep(
                step_number=step_num,
                expression=expr,
                status=status,  # type: ignore[arg-type]
                error_category=s.error_category if step_num == s.first_incorrect_step else "None",
                explanation=s.step_explanations[idx],
                expected_transformation=s.correct_step if step_num == s.first_incorrect_step else None,
                verification_source=(
                    "sympy_verified" if sympy_check.sympy_verified else "deterministic_demo"
                ),
            )
        )

    return AnalysisResult(
        session_id=session_id,
        mode="deterministic_demo",
        topic=s.topic,
        question=s.question,
        recognized_attempt=s.steps_raw,
        steps=steps,
        first_incorrect_step=s.first_incorrect_step,
        mistake_detail=MistakeDetail(
            step_number=s.first_incorrect_step,
            student_step=s.steps_raw[s.first_incorrect_step - 1],
            expected_step=s.correct_step,
            exact_error=s.exact_error,
            why_reasoning_is_incorrect=s.why_reasoning_is_incorrect,
            underlying_concept=s.underlying_concept,
            error_category=s.error_category,
            visual_breakdown=s.visual_breakdown,
            initial_teacher_message=s.initial_teacher_message,
        ),
        all_steps_correct=False,
        thinking_confidence="High confidence",
        uncertain_expressions=[],
        sympy_verified=sympy_check.sympy_verified,
        verification_note=(
            "Deterministic Demo Mode active. "
            + (
                "Symbolic steps verified with SymPy."
                if sympy_check.sympy_verified
                else "Using verified Class 10 scenario dataset."
            )
        ),
        hints=s.hints,
        full_worked_solution=s.full_worked_solution,
        processing_stages=[
            ProcessingStage(
                stage="Reading your question",
                status="completed",
                detail=f"Loaded verified Class 10 {s.topic} problem.",
            ),
            ProcessingStage(
                stage="Understanding your handwriting",
                status="completed",
                detail="Extracted structured notebook lines from demo scenario.",
            ),
            ProcessingStage(
                stage="Breaking down your solution",
                status="completed",
                detail=f"Segmented {len(s.steps_raw)} sequential mathematical steps.",
            ),
            ProcessingStage(
                stage="Checking mathematical steps",
                status="completed" if sympy_check.sympy_verified else "fallback",
                detail=(
                    "Verified algebraic transitions with SymPy."
                    if sympy_check.sympy_verified
                    else "Evaluated steps using Class 10 domain rules."
                ),
            ),
            ProcessingStage(
                stage="Finding where your thinking changed",
                status="completed",
                detail=f"Identified Step {s.first_incorrect_step} ({s.error_category}).",
            ),
        ],
        scenario_id=s.id,
    )
