from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.patient import Gender

CityStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]


class PatientCreate(BaseModel):
    city: CityStr
    age: Annotated[int, Field(gt=10, le=120)]
    gender: Gender
    height: Annotated[float, Field(gt=0)]
    weight: Annotated[float, Field(gt=0)]


class PatientUpdate(BaseModel):
    city: CityStr | None = None
    age: Annotated[int, Field(gt=10, le=120)] | None = None
    gender: Gender | None = None
    height: Annotated[float, Field(gt=0)] | None = None
    weight: Annotated[float, Field(gt=0)] | None = None


class PatientResponse(BaseModel):
    id: int
    user_id: int
    city: str
    age: int
    gender: Gender
    height: float
    weight: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)