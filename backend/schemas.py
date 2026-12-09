from datetime import date as date_type
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TransactionCreate(BaseModel):
    """Data the client sends when adding a transaction."""

    model_config = ConfigDict(str_strip_whitespace=True)

    type: Literal["Income", "Expense"]
    category: str = Field(min_length=1, max_length=50)
    amount: float = Field(gt=0, le=1_000_000_000)
    description: str = Field(default="", max_length=200)


class Transaction(TransactionCreate):
    """A saved transaction, as returned by the API."""

    id: str
    date: date_type


class CategoryTotal(BaseModel):
    category: str
    total: float


class Summary(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    expenses_by_category: list[CategoryTotal]