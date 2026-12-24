from fastapi import APIRouter
from fastapi.responses import JSONResponse

from src.schemas.evaluation_schema import Evaluation, EvaluationRequest, Evaluations
from src.services.flag_service import FlagService
from src.utils.dependencies import CurrentProject

# The paths of the OpenFeature Remote Evaluation Protocol, so its clients work here
router = APIRouter(prefix="/ofrep/v1/evaluate/flags")


@router.post("", response_model=Evaluations)
async def evaluate_flags(project: CurrentProject, body: EvaluationRequest):
    """
    How the flags are for one person. The ones that were never changed aren't here, and
    the project has to take them as off.
    """
    user = body.context.targetingKey
    return Evaluations(flags=await FlagService.evaluate(project.id, user))


@router.post("/{key}", response_model=Evaluation)
async def evaluate_flag(project: CurrentProject, key: str, body: EvaluationRequest):
    user = body.context.targetingKey
    for evaluation in await FlagService.evaluate(project.id, user):
        if evaluation.key == key:
            return evaluation
    return JSONResponse({"key": key, "errorCode": "FLAG_NOT_FOUND"}, status_code=404)
