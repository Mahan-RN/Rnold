from pydantic import BaseModel, ConfigDict

from src.models import Difficulty


class ProblemsResponse(BaseModel):
    id: int
    topic_id: int
    sort_order: int
    title: str
    difficulty: Difficulty

    model_config = ConfigDict(from_attributes=True)


class ProblemResponse(BaseModel):
    id: int
    topic_id: int
    sort_order: int
    title: str
    description: str
    difficulty: int
    starter_code: str

    model_config = ConfigDict(from_attributes=True)


class CreateProblemRequest(BaseModel):
    topic_id: int
    sort_order: int
    title: str
    description: str
    difficulty: Difficulty
    starter_code: str


class PatchProblemRequest(BaseModel):
    topic_id: int | None = None
    sort_order: int | None = None
    title: str | None = None
    description: str | None = None
    difficulty: Difficulty | None = None
    starter_code: str | None = None
