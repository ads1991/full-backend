from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.auth import GoogleAuthRequest, Token, GoogleUserInfo
from app.schemas.user import UserInDB
from app.services.auth import verify_google_token, get_or_create_user, create_tokens_for_user
from app.utils.security import get_current_user
from app.models.user import User
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/auth", tags=["Authentication"])


class DevLoginRequest(BaseModel):
    email: EmailStr
    name: str


@router.post("/google/login", response_model=Token)
async def google_login(
    auth_request: GoogleAuthRequest,
    db: Session = Depends(get_db)
):
    """
    Login with Google OAuth token

    - Verifies Google OAuth token from frontend
    - Creates or updates user in database
    - Returns JWT access and refresh tokens
    """
    # Verify Google token and get user info
    google_user_info = await verify_google_token(auth_request.token)

    # Get or create user in database
    user = get_or_create_user(db, google_user_info)

    # Create JWT tokens
    tokens = create_tokens_for_user(user)

    return tokens


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """
    Logout current user

    Note: Since we're using JWT tokens, actual logout is handled client-side
    by removing the tokens. This endpoint is here for completeness.
    """
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserInDB)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current authenticated user information
    """
    return current_user


@router.post("/refresh", response_model=Token)
async def refresh_token(current_user: User = Depends(get_current_user)):
    """
    Refresh access token

    Returns new access and refresh tokens
    """
    tokens = create_tokens_for_user(current_user)
    return tokens


@router.post("/dev/login", response_model=Token)
async def dev_login(
    login_request: DevLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Development-only login endpoint (bypass Google OAuth)

    For testing purposes only. Use your email and name to create a test account.
    """
    # Create a fake Google user info
    google_user_info = GoogleUserInfo(
        google_id=f"dev_{login_request.email}",
        email=login_request.email,
        name=login_request.name,
        profile_picture="https://via.placeholder.com/150"
    )

    # Get or create user
    user = get_or_create_user(db, google_user_info)

    # Create tokens
    tokens = create_tokens_for_user(user)

    return tokens
