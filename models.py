from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=120)


class SupplierCreate(BaseModel):
    id: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=120)


class UserCreate(BaseModel):
    firstname: str = Field(min_length=1, max_length=80)
    lastname: str = Field(min_length=1, max_length=80)
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["ADMIN", "OPERATOR"] = "OPERATOR"


class LoginRequest(BaseModel):
    username: str
    password: str


class FirstWeightRequest(BaseModel):
    supplier_id: str
    product_id: int
    tare_weight: float = Field(ge=0)


class SecondWeightRequest(BaseModel):
    gross_weight: float = Field(gt=0)
