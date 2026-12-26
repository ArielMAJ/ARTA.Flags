from collections.abc import Sequence

from fastapi_async_sqlalchemy import db
from sqlalchemy import delete, func, select, text

from src.database.models.flag_change_model import FlagChangeModel
from src.schemas.evaluation_schema import Evaluation
from src.schemas.flag_schema import FlagChange, FlagRules
from src.services.rollout import evaluate

CHANGES_SHOWN = 20


class FlagService:
    @staticmethod
    async def get_all(project: str) -> Sequence[FlagChangeModel]:
        """The last change of each flag, which is how it is now."""
        last = (
            select(func.max(FlagChangeModel.id))
            .where(FlagChangeModel.project == project)
            .group_by(FlagChangeModel.key)
        )
        flags = await db.session.scalars(
            select(FlagChangeModel)
            .where(FlagChangeModel.id.in_(last))
            .order_by(FlagChangeModel.key)
        )
        return flags.all()

    @staticmethod
    async def get_changes(project: str, key: str) -> Sequence[FlagChangeModel]:
        """Newest first."""
        changes = await db.session.scalars(
            select(FlagChangeModel)
            .where(FlagChangeModel.project == project, FlagChangeModel.key == key)
            .order_by(FlagChangeModel.id.desc())
            .limit(CHANGES_SHOWN)
        )
        return changes.all()

    @classmethod
    async def change(
        cls, project: str, key: str, change: FlagChange
    ) -> FlagChangeModel:
        """Asking for how it already is changes nothing, not even who did it."""
        await cls._wait_for_turn(project, key)
        changes = await cls.get_changes(project, key)
        rules = change.model_dump(exclude={"changed_by"})
        if changes and FlagRules.model_validate(changes[0]).model_dump() == rules:
            return changes[0]
        created = FlagChangeModel(
            project=project, key=key, changed_by=change.changed_by, **rules
        )
        db.session.add(created)
        await db.session.flush()
        return created

    @classmethod
    async def delete(cls, project: str, key: str) -> bool:
        """Whether there was one. Its history goes too."""
        await cls._wait_for_turn(project, key)
        deleted = await db.session.scalars(
            delete(FlagChangeModel)
            .where(FlagChangeModel.project == project, FlagChangeModel.key == key)
            .returning(FlagChangeModel.id)
        )
        return bool(deleted.all())

    @staticmethod
    async def _wait_for_turn(project: str, key: str) -> None:
        """One at a time for each flag, until the end of the transaction."""
        await db.session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:flag))"),
            {"flag": f"{project}/{key}"},
        )

    @classmethod
    async def evaluate(cls, project: str, user: str | None) -> list[Evaluation]:
        """How each flag is for one person, or for someone who didn't say who they are."""
        evaluations = []
        for flag in await cls.get_all(project):
            reason = evaluate(project, flag.key, flag, user)
            evaluations.append(
                Evaluation(
                    key=flag.key,
                    value=reason.is_on,
                    variant="on" if reason.is_on else "off",
                    reason=reason,
                )
            )
        return evaluations
