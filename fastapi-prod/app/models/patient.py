from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func, Enum
from sqlalchemy.orm import Mapped, mapped_column
from app.models.user import Base
from enum import StrEnum

class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"

class Patient(Base):
    __tablename__ = "patients"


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


    @validates("age")
    def validate_age(self, key:str, value:int) -> int:
        if value <= 10:
            raise ValueError("Patient age must be greater than 10")
        return value

    @validates("height")
    def validate_height(self, key:str, value:float) -> float:
        if value <= 0:
            raise ValueError("Height Must be in positive")
        return value
    
    @validates("weight")
    def validate_weight(self, key:str, value:float) -> float:
        if value <= 0:
            raise ValueError("Weight Must be in positive")
        return value

    
        
