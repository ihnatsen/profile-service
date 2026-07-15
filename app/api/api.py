from fastapi import APIRouter

from app.api.endpoints.accounts import router as accounts_router
from app.api.endpoints.card_router import router as card_router
from app.api.endpoints.contact_us import router as contact_us_router
from app.api.endpoints.health import router as health_router
from app.api.routers.auth_router import router as auth_user
from app.api.routers.internal_users_router import router as internal_users_router
from app.notifications.routes import router as notifications_router
from app.api.view.city_list_view import router as city_list
from app.api.view.resend_temp_password_view import router as resend_temp_password_router
from app.profile.views.address_info_view import router as address_info_view

api = APIRouter()

api.include_router(accounts_router)
api.include_router(health_router)
api.include_router(card_router)
api.include_router(contact_us_router)
api.include_router(city_list)
api.include_router(address_info_view)
api.include_router(resend_temp_password_router)
api.include_router(auth_user)
api.include_router(internal_users_router)
api.include_router(notifications_router)
