from pydantic import BaseModel


class ErrorDetail(BaseModel):
    key: str
    message: str
    code: str | None = None
