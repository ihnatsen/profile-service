from pydantic import BaseModel


class ResendTemporaryPasswordResponse(BaseModel):
    """Response model for resend temporary password endpoint."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Password resent successfully"
            }
        }
