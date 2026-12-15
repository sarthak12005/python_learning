from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

class PostCreate(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    content: str = Field(min_length=1)
    author_id: int | None = None

class PostResponse(BaseModel):
    id: int
    title: str
    content:str
    author_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class PostUpdate(BaseModel):
    post_id: int
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]