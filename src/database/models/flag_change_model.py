from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class ModelBase(DeclarativeBase):
    pass


class FlagChangeModel(ModelBase):
    """
    One line each time a flag changed, with everything about it. The last one says how it
    is now, and a flag without any was never turned on. A flag is of one project, so two
    projects can have different flags with the same key.
    """

    __tablename__ = "flag_changes"
    __table_args__ = (
        Index("ix_flag_changes_flag", "project", "key", "id"),
        CheckConstraint("percentage BETWEEN 0 AND 100", name="percentage_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project: Mapped[str] = mapped_column(String(40))
    key: Mapped[str] = mapped_column(String(60))
    enabled: Mapped[bool]
    rollout: Mapped[str] = mapped_column(String(20))
    percentage: Mapped[int]
    users: Mapped[list[str]] = mapped_column(ARRAY(String(255)))
    excluded_users: Mapped[list[str]] = mapped_column(ARRAY(String(255)))
    changed_by: Mapped[str] = mapped_column(String(255))
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
