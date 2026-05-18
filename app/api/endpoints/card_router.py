from fastapi import APIRouter, Depends, HTTPException, status

from app.api.helper.dependencies import CurrentUser, get_current_user
from app.api.schemas.product_schemas import ProductsResponse
from app.api.services.card_service import ProductService

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/", response_model=ProductsResponse)
async def get_products(
    current_user: CurrentUser = Depends(get_current_user),
) -> ProductsResponse:
    try:
        return await ProductService.get_products(current_user.access_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load product list",
        )
