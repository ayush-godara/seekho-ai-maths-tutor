from typing import Literal, Optional
from pydantic import BaseModel, Field


StepStatus = Literal[
    "correct",
    "incorrect",
    "dependent_error",
    "not_evaluated",
]

ErrorCategory = Literal[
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
]

ConfidenceLevel = Literal[
    "High confidence",
    "Needs confirmation",
    "Uncertain handwriting",
]

VerificationSource = Literal[
    "sympy_verified",
    "ai_diagnostic",
    "deterministic_demo",
]


class SolutionStep(BaseModel):
    step_number: int = Field(..., ge=1)
    expression: str
    status: StepStatus = "not_evaluated"
    error_category: ErrorCategory = "None"
    explanation: str = ""
    expected_transformation: Optional[str] = None
    verification_source: VerificationSource = "ai_diagnostic"
    handwriting_uncertain: bool = False
    uncertainty_note: Optional[str] = None


class MistakeDetail(BaseModel):
    step_number: int
    student_step: str
    expected_step: str
    exact_error: str
    why_reasoning_is_incorrect: str
    underlying_concept: str
    error_category: ErrorCategory
    visual_breakdown: list[str] = Field(default_factory=list)
    initial_teacher_message: str


class ProgressiveHints(BaseModel):
    level_1_gentle_nudge: str
    level_2_conceptual_clue: str
    level_3_guided_example: str
    level_4_partial_guidance: str
    level_5_clear_explanation: str


class ProcessingStage(BaseModel):
    stage: str
    status: Literal["completed", "fallback", "skipped"]
    detail: str


class AnalysisResult(BaseModel):
    session_id: str
    mode: Literal["live_ai", "deterministic_demo", "manual_sympy"]
    topic: str = "Class 10 Mathematics"
    question: str
    recognized_attempt: list[str]
    steps: list[SolutionStep]
    first_incorrect_step: Optional[int] = None
    mistake_detail: Optional[MistakeDetail] = None
    all_steps_correct: bool = False
    thinking_confidence: ConfidenceLevel = "High confidence"
    uncertain_expressions: list[str] = Field(default_factory=list)
    sympy_verified: bool = False
    verification_note: str = ""
    hints: Optional[ProgressiveHints] = None
    full_worked_solution: list[str] = Field(default_factory=list)
    processing_stages: list[ProcessingStage] = Field(default_factory=list)
    scenario_id: Optional[str] = None
    question_image_preview: Optional[str] = None
    attempt_image_preview: Optional[str] = None


class ConfirmStepsRequest(BaseModel):
    session_id: str
    question: str
    steps: list[str] = Field(..., min_length=1)
