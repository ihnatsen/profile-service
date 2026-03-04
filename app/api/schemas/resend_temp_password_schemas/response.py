from app.auth.schemas.base import CamelModel


class ResendTemporaryPasswordResponse(CamelModel):
    """Response model for resend temporary password endpoint."""

    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Password resent successfully"
            }
        }
