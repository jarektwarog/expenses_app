from typing import List, Optional
from datetime import date
from pydantic import BaseModel, Field, ConfigDict


class ReceiptItem(BaseModel):
    name: str = Field(description="Pełna nazwa zakupionego towaru lub usługi")
    price: float = Field(description="Cena ostateczna za pozycję po uwzględnieniu rabatów")
    category: str = Field(description="Przypisana kategoria z listy dostarczonej przez użytkownika")

class ReceiptResponse(BaseModel):
    shop_name: Optional[str] = Field(default=None, description="Nazwa sklepu lub sprzedawcy")
    date: str = Field(
        default_factory=lambda: date.today().strftime("%Y-%m-%d"),
        description="Dzisiejsza data w formacie YYYY-MM-DD"
    )
    total_amount: Optional[float] = Field(default=None, description="Łączna kwota do zapłaty")
    category: str = Field(description="Przypisana kategoria z listy dostarczonej przez użytkownika")
    sum: float = Field(description="Suma cen po uwzględnieniu rabatów w danej kategorii")
    items: List[ReceiptItem] = Field(default_factory=list, description="Lista zakupionych pozycji w danej kategorii")

class ExpenseItem(BaseModel):
    date: date
    category: str
    amount: float

    class Config:
        from_attributes = True

class IncomeItem(BaseModel):
    date: date
    category: str
    amount: float

    class Config:
        from_attributes = True

class ExpenseCategoryItem(BaseModel):
    name: str

class IncomeCategoryItem(BaseModel):
    name: str
