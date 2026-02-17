import boto3  # type: ignore[import-untyped]
from functools import lru_cache


from app.core.config import settings


@lru_cache()
def get_cognito_client():
    return boto3.client(
        "cognito-idp",
        region_name=settings.aws.region,
    )
