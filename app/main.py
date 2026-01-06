from fastapi import FastAPI
from app.api.routers.card_router import router as card_router
from app.api.routers.profile_router import router as profile_router
from app.api.endpoints.health import router as health_router

app = FastAPI()

app.include_router(card_router)
app.include_router(profile_router)
app.include_router(health_router)
