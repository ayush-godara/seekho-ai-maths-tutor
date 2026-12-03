# ThinkBack AI — Demo Scenarios & Sample Images

This folder contains demonstration resources for evaluating ThinkBack AI without requiring external API keys or real student photographs.

## Included Assets

- `VIDEO_SCRIPT.md`: Complete 5-minute walkthrough script and recording checklist.
- `generate_samples.py`: Script that creates clean synthetic test images using Pillow.
- `sample_images/`: Synthetic sample images (`question_linear.png` and `attempt_linear.png`) for testing the file upload pipeline.

## Included Class 10 Demo Scenarios (Served via `/api/demo/scenarios`)

1. **Linear Equations** *(Featured)*: `2(x + 3) = 14` — Incorrect distribution in Step 2 (`2x + 3 = 14`), with SymPy verification and Quick + Struggling Learner scripts.
2. **Quadratic Equations**: `x^2 - 5x + 6 = 0` — Sign error in middle-term grouping `(x + 2)(x + 3) = 0`.
3. **Polynomials**: `(x + 3)^2` — Missing `2ab` cross-term in binomial square expansion.
4. **Arithmetic Progression**: `10th term of 2, 5, 8, 11...` — Using `n*d` instead of `(n - 1)*d`.
5. **Trigonometry**: `sin^2(30°) + cos^2(30°) + tan(45°)` — Squaring fraction denominator error `(1/2)^2 -> 1/2`.
6. **Coordinate Geometry**: Distance between `A(2, 3)` and `B(5, 7)` — Sign error between squared differences.
7. **Triangles**: Basic Proportionality Theorem — Reporting segment `EC` instead of full side `AC = AE + EC`.
8. **Statistics**: Grouped Data Mean — Dividing by number of classes instead of total frequency `Σf_i`.
