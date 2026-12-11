
from pydantic import AliasChoices, BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr = Field(
        validation_alias=AliasChoices("email", "correo"),
        serialization_alias="correo",
    )
    password: str = Field(..., min_length=1)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    sub: str | None = None
