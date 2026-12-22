from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.models.user import Base


from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.models.user import Base


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (
        CheckConstraint("age > 10", name="ck_patients_age_gt_10"),
        CheckConstraint("height > 0", name="ck_patients_height_gt_0"),
        CheckConstraint("weight > 0", name="ck_patients_weight_gt_0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    city: Mapped[str] = mapped_column(String(250), nullable=False)
    age: Mapped[int] = mapped_column(nullable=False)
    gender: Mapped[Gender] = mapped_column(
        SAEnum(
            Gender,
            name="gender_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
            native_enum=False,
        ),
        nullable=False,
    )
    height: Mapped[float] = mapped_column(nullable=False)
    weight: Mapped[float] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @validates("age")
    def validate_age(self, key: str, value: int) -> int:
        if value <= 10:
            raise ValueError("Patient age must be greater than 10")
        return value

    @validates("height")
    def validate_height(self, key: str, value: float) -> float:
        if value <= 0:
            raise ValueError("Height must be positive")
        return value

    @validates("weight")
    def validate_weight(self, key: str, value: float) -> float:
        if value <= 0:
            raise ValueError("Weight must be positive")
        return value
