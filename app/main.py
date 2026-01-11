from fastapi import FastAPI
from app.api.routers.card_router import router as card_router
from app.api.api import (
    api_router as auth_user,
    personal_info
)
from app.api.endpoints.health import router as health_router


app = FastAPI()

app.include_router(card_router)
app.include_router(auth_user)
app.include_router(health_router)
