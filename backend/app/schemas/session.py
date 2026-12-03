from typing import Optional
from pydantic import BaseModel
from app.schemas.analysis import AnalysisResult, SolutionStep
from app.schemas.tutor import LearnerState, TutorMessage


class SessionSummary(BaseModel):
    id: str
    question: str
    topic: str
    mode: str
    first_incorrect_step: Optional[int] = None
    error_category: str = "None"
    understanding_status: str = "initial"
    mistake_corrected: bool = False
    created_at: str


class SessionDetail(BaseModel):
    id: str
    analysis: AnalysisResult
    steps: list[SolutionStep]
    interactions: list[TutorMessage]
    learner_state: LearnerState
    created_at: str


class WeaknessStat(BaseModel):
    error_category: str
    count: int
    resolved_count: int


class SessionsListResponse(BaseModel):
    sessions: list[SessionSummary]
    weakness_tracker: list[WeaknessStat]
    total_sessions: int
    resolved_sessions: int
