from fastapi.routing import APIRouter

from src.entrypoints import evaluation, flag

router = APIRouter()
router.include_router(flag.router, tags=["Flags"])
router.include_router(evaluation.router, tags=["Evaluation"])

__all__ = ["router"]
