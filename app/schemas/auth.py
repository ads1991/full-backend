from pydantic import BaseModel
from typing import Optional
from app.schemas.user import UserInDB


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserInDB


class TokenData(BaseModel):
    user_id: Optional[int] = None
    google_id: Optional[str] = None


class GoogleAuthRequest(BaseModel):
    token: str  # Google OAuth token from frontend


class GoogleUserInfo(BaseModel):
    google_id: str
    email: str
    name: str
    profile_picture: Optional[str] = None
