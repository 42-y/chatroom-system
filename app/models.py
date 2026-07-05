import re
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator


# ─── User ────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    nickname: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: int
    nickname: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Auth ────────────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ─── Message ──────────────────────────────────────────────────────────────────

class MessageSend(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    receiver_id: int | None = None  # None → public message


class MessageOut(BaseModel):
    id: int
    sender_id: int
    sender_nickname: str
    receiver_id: int | None = None
    group_id: int | None = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Group ───────────────────────────────────────────────────────────────────

class GroupCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)


class GroupOut(BaseModel):
    id: int
    name: str
    creator_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class GroupMemberOut(BaseModel):
    id: int
    nickname: str


# ─── WebSocket ───────────────────────────────────────────────────────────────

class WSMessage(BaseModel):
    type: str  # "public" | "private" | "system" | "online_users"
    data: dict
