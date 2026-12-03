from typing import Literal, Optional
from pydantic import BaseModel


PersonaType = Literal["quick_learner", "struggling_learner"]


class SimulatedTurn(BaseModel):
    turn_number: int
    student_message: str
    expected_adaptation: str
    action_type: Literal["respond", "reattempt", "reflect"] = "respond"


class DemoScenarioSummary(BaseModel):
    id: str
    title: str
    topic: str
    difficulty: str
    question: str
    student_attempt_preview: list[str]
    error_category: str
    featured: bool = False
    has_persona_scripts: bool = True


class DemoScenarioDetail(DemoScenarioSummary):
    first_incorrect_step: int
    correct_step: str
    conceptual_explanation: str
    quick_learner_script: list[SimulatedTurn]
    struggling_learner_script: list[SimulatedTurn]


class DemoStartRequest(BaseModel):
    scenario_id: str = "linear_distributive"
    persona: Optional[PersonaType] = None
