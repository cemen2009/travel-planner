from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator

class PlaceBase(BaseModel):
    external_id: str = Field(..., min_length=1, description="External ID from Art Institute of Chicago API")
    notes: Optional[str] = Field("", description="Notes about the place")

class PlaceCreate(PlaceBase):
    pass

class PlaceUpdate(BaseModel):
    notes: Optional[str] = Field(None, description="Notes to update")
    visited: Optional[bool] = Field(None, description="Set whether the place is visited")

class PlaceResponse(PlaceBase):
    id: int
    project_id: int
    title: str
    artist_display: Optional[str] = None
    visited: bool

    model_config = ConfigDict(from_attributes=True)


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Name of the travel project")
    description: Optional[str] = Field(None, description="Optional description of the project")
    start_date: Optional[date] = Field(None, description="Optional start date of the project")

class ProjectCreate(ProjectBase):
    places: Optional[List[PlaceCreate]] = Field(
        None,
        max_length=10,
        description="Optional initial list of places to add to the project (max 10)"
    )

    @field_validator("places")
    @classmethod
    def validate_unique_external_ids(cls, value):
        if value:
            ext_ids = [p.external_id for p in value]
            if len(ext_ids) != len(set(ext_ids)):
                raise ValueError("Duplicate external place IDs are not allowed in the same request.")
        return value

class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Name of the travel project")
    description: Optional[str] = Field(None, description="Optional description of the project")
    start_date: Optional[date] = Field(None, description="Optional start date of the project")

class ProjectResponse(ProjectBase):
    id: int
    completed: bool
    places: List[PlaceResponse] = []

    model_config = ConfigDict(from_attributes=True)
