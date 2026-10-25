from sqlalchemy import Column, Integer, String, Float, Date
from app.database import Base

class DBExpense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, index=True)
    category = Column(String, index=True)
    amount = Column(Float)


class DBIncome(Base):
    __tablename__ = "incomes"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, index=True)
    category = Column(String, index=True)
    amount = Column(Float)


class DBExpenseCategory(Base):
    __tablename__ = "expense_category"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)


class DBIncomeCategory(Base):
    __tablename__ = "income_category"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
