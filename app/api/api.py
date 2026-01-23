from fastapi import APIRouter
from app.api.endpoints import (
    personal_info
)

api = APIRouter()

api.include_router(personal_info.router)