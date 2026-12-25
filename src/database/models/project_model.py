from datetime import UTC, datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.models.flag_change_model import ModelBase


def _now() -> datetime:
    return datetime.now(UTC)


class ProjectModel(ModelBase):
    """One that was registered by who takes care of all of them, and not in `PROJECTS`."""

    __tablename__ = "projects"

    slug: Mapped[str] = mapped_column(String(40), primary_key=True)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ProjectKeyModel(ModelBase):
    """A key of any project, also of the ones in `PROJECTS`. Only its hash is known."""

    __tablename__ = "project_keys"

    id: Mapped[int] = mapped_column(primary_key=True)
    project: Mapped[str] = mapped_column(String(40), index=True)
    key_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    revoked_by: Mapped[str | None] = mapped_column(String(255))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
