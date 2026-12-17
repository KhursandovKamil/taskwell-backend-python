from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class EntitySchema(Schema):
    id: int
    name: str
    inserted_on: datetime
    updated_on: datetime
