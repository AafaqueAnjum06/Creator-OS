from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CurrentUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    picture: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
