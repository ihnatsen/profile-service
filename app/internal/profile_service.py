from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from sqlalchemy import select, text, bindparam

from app.internal.profile_exception import UserNotFoundException
from app.profile.models import User as UserModel
from app.internal.profile_schemas import ListUserDetailsResponse, UserDetails


class InternalService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_id_by_cognito_sub(self, cogito_sub: str) -> UUID:
        query = select(UserModel.id).where(UserModel.cognito_sub == cogito_sub)

        response = await self.db.execute(query)
        result = response.scalar_one_or_none()
        if result is None:
            raise UserNotFoundException

        return result

    async def get_users_details_by_id(self, ids: list[UUID]) -> ListUserDetailsResponse:
        query = text("""
                     WITH users_with_billing AS (
                         SELECT user_id
                         FROM addresses
                         WHERE address_type = 'BILLING'
                           AND user_id IN :ids
                     ),
                          preferred_addresses AS (
                              SELECT
                                  a.user_id,
                                  a.street,
                                  a.country,
                                  a.city,
                                  a.house_number,
                                  a.apartment,
                                  a.postal_code
                              FROM addresses AS a
                              WHERE a.address_type = 'BILLING'
                                AND a.user_id IN :ids

                              UNION ALL

                              SELECT
                                  a.user_id,
                                  a.street,
                                  a.country,
                                  a.city,
                                  a.house_number,
                                  a.apartment,
                                  a.postal_code
                              FROM addresses AS a
                              WHERE a.address_type = 'REGISTRATION'
                                AND a.user_id IN :ids
                                AND a.user_id NOT IN (
                                  SELECT user_id
                                  FROM users_with_billing
                              )
                          )
                     SELECT
                         u.id,
                         CONCAT_WS(
                                 ' ',
                                 u.first_name,
                                 u.last_name,
                                 NULLIF(u.middle_name, '')
                         ) AS full_name,
                         pa.street,
                         pa.country,
                         pa.city,
                         pa.house_number,
                         pa.apartment,
                         pa.postal_code
                     FROM users AS u
                              JOIN preferred_addresses AS pa
                                   ON pa.user_id = u.id
                     WHERE u.id IN :ids
                     """).bindparams(bindparam("ids", expanding=True))

        results = await self.db.execute(
            query,
            {"ids": ids},
        )
        users = [UserDetails(**row) for row in results.mappings().all()]

        return ListUserDetailsResponse(users=users)
