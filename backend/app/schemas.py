from datetime import datetime

from pydantic import BaseModel, HttpUrl


class MonitorCreate(BaseModel):
    url: HttpUrl


class CheckOut(BaseModel):
    status_code: int | None
    response_time_ms: float | None
    is_up: bool
    error: str | None
    checked_at: datetime

    class Config:
        from_attributes = True


class MonitorOut(BaseModel):
    id: int
    url: str
    created_at: datetime
    latest_check: CheckOut | None = None

    class Config:
        from_attributes = True
