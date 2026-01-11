from sqlalchemy import Column, Date, Integer, String

from app.db.models.base import Base

#This model will be modified later
class Profile(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    # Personal info
    first_name = Column(String(30), nullable=False)
    last_name = Column(String(30), nullable=False)
    middle_name = Column(String(30))
    passport_id = Column(String(20), unique=True, index=True, nullable=False)
    birth_date = Column(Date, nullable=False)

    # Contact info
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=False)

    # Address
    street = Column(String, nullable=False)
    house_number = Column(String, nullable=False)
    apartment = Column(String)
    country = Column(String, nullable=False)
    postal_code = Column(String, nullable=False)
    city = Column(String, nullable=False)

    # When created
    #.....
