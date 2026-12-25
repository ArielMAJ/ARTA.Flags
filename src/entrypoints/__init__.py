from fastapi.routing import APIRouter

from src.entrypoints import evaluation, flag, projects

router = APIRouter()
router.include_router(flag.router, tags=["Flags"])
router.include_router(evaluation.router, tags=["Evaluation"])
router.include_router(projects.router, prefix="/projects", tags=["Projects"])

__all__ = ["router"]
