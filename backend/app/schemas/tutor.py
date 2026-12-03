from typing import Literal, Optional
from pydantic import BaseModel, Field


UnderstandingStatus = Literal[
    "initial",
    "exploring",
    "confused",
    "progressing",
    "understood",
    "corrected",
    "completed",
]

TeachingStrategy = Literal[
    "socratic_nudge",
    "conceptual_clue",
    "simpler_example",
    "partial_scaffold",
    "direct_breakdown",
    "verify_and_praise",
]


class LearnerState(BaseModel):
    session_id: str
    current_mistake_step: Optional[int] = None
    current_hint_level: int = Field(default=1, ge=1, le=5)
    failed_attempts: int = Field(default=0, ge=0)
    understanding_status: UnderstandingStatus = "initial"
    teaching_strategy: TeachingStrategy = "socratic_nudge"
    concept: str = ""
    mistake_corrected: bool = False
    reflection_completed: bool = False
    final_reflection: Optional[str] = None
    full_solution_unlocked: bool = False
    response_history: list[str] = Field(default_factory=list)


class TutorHintRequest(BaseModel):
    session_id: str
    requested_level: Optional[int] = Field(default=None, ge=1, le=5)
    prefer_simpler: bool = False


class TutorRespondRequest(BaseModel):
    session_id: str
    student_message: str = Field(..., min_length=1, max_length=2000)


class ReattemptRequest(BaseModel):
    session_id: str
    corrected_step: str = Field(..., min_length=1, max_length=500)


class ReflectionRequest(BaseModel):
    session_id: str
    reflection: str = Field(..., min_length=3, max_length=2000)


class RevealSolutionRequest(BaseModel):
    session_id: str
    confirm_reveal: bool = True


class TutorMessage(BaseModel):
    id: Optional[int] = None
    message_type: Literal["tutor", "student", "system"]
    message: str
    hint_level: int = 1
    created_at: Optional[str] = None


class TutorActionResponse(BaseModel):
    session_id: str
    tutor_message: str
    learner_state: LearnerState
    hint_level_used: int
    strategy_used: TeachingStrategy
    adapted_due_to_confusion: bool = False
    mistake_resolved: bool = False
    prompt_for_reattempt: bool = False
    prompt_for_reflection: bool = False
    can_reveal_solution: bool = False
    verification_method: str = "state_machine"
    full_solution_steps: Optional[list[str]] = None
