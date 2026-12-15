from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, EmailStr

class PatientCreate(BaseModel):
    city: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    age: Annotated[int, Field(ge=10)]
    gender: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    height: Annotated[float, Field(ge=1.0)]
    weight: Annotated[float, Field(ge=1.0)]
    email: EmailStr
    full_name: Annotated[str, Field(min_length=3, max_length=100)]
    

    