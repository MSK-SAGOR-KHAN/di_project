from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class BarcodeVerifyRequest(BaseModel):
    barcode: str = Field(..., min_length=4, max_length=64)


class IngredientsVerifyRequest(BaseModel):
    ingredients_text: str = Field(..., min_length=2)
    product_name: str = "Manual Ingredient Check"
    brand: str = "User Input"


class KnowledgeBaseUpsertRequest(BaseModel):
    ingredient: str = Field(..., min_length=1)
    status: str = Field(..., pattern="^(Halal|Mushbooh|Haram)$")
    evidence: str = Field(..., min_length=3)
    reference: str = Field(..., min_length=2)
    source: str = Field(..., min_length=2)
    confidence: float = Field(0.95, ge=0.0, le=1.0)


class UserRoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(user|admin)$")
    is_active: bool = True


class ScanHistoryOut(BaseModel):
    id: int
    barcode: str
    product_name: str
    brand: str
    verdict: str
    confidence: float
    risk_score: float
    explanation_summary: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SystemLogOut(BaseModel):
    id: int
    level: str
    module: str
    message: str
    user_email: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
