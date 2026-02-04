from fastapi import FastAPI

from .api.api import api
from .core.error_handling.exception_handler import register_exception_handlers
from .registration.api_router import router as registration_router


app = FastAPI()

register_exception_handlers(app)

app.include_router(api)
app.include_router(registration_router)