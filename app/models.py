from sqlalchemy import Column, Integer, String, Float, Date
from app.database import Base

class DBExpense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, index=True)
    category = Column(String, index=True)
    amount = Column(Float)


class DBCategory(Base):
    __tablename__ = "category"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
