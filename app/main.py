from fastapi import FastAPI

from app.api.api import api
from app.core.error_handling.exception_handler import register_exception_handlers
from app.profile.api_router import router as registration_router
<<<<<<< HEAD
from app.api.routers.auth_router import router as auth_router
from app.api.endpoints.health import router as health_router
from app.auth.api_router import router as password_router
=======
>>>>>>> ca588beae543c1e4fd91ac76f11fecb8c959a8ae

app = FastAPI()

register_exception_handlers(app)
app.include_router(api)
app.include_router(registration_router)
app.include_router(password_router)
