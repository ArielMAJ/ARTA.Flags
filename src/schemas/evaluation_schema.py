"""The names of the OpenFeature Remote Evaluation Protocol."""

from typing import Annotated

from pydantic import BaseModel, Field


class Context(BaseModel):
    # What else it has is accepted and not used
    targetingKey: Annotated[str, Field(max_length=255)] | None = None
    """Who is asking, written as in the lists of users"""


class EvaluationRequest(BaseModel):
    context: Context = Context()


class Evaluation(BaseModel):
    key: str
    value: bool
    variant: str
    reason: str


class Evaluations(BaseModel):
    flags: list[Evaluation]
