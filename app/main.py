from fastapi import FastAPI
from .api.routers.card_router import router as card_router
from app.registration.views.profile_agreement_view import router as profile_router
from .api.endpoints.health import router as health_router
from .api.api import api
from app.core.error_handling.exception_handler import register_exception_handlers
from app.registration.api_router import router as contact_api_router


app = FastAPI()

register_exception_handlers(app)

app.include_router(card_router)
app.include_router(profile_router)
app.include_router(health_router)
app.include_router(contact_api_router)
app.include_router(api)