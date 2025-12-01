from google.oauth2 import id_token
from google.auth.transport import requests
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.config import settings
from app.models.user import User
from app.schemas.auth import GoogleUserInfo, Token
from app.utils.security import create_access_token, create_refresh_token


async def verify_google_token(token: str) -> GoogleUserInfo:
    """Verify Google OAuth token and extract user information"""
    try:
        # Verify the token
        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID
        )

        # Extract user information
        google_id = idinfo.get("sub")
        email = idinfo.get("email")
        name = idinfo.get("name")
        picture = idinfo.get("picture")

        if not google_id or not email or not name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Google token"
            )

        return GoogleUserInfo(
            google_id=google_id,
            email=email,
            name=name,
            profile_picture=picture
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token"
        )


def get_or_create_user(db: Session, google_user_info: GoogleUserInfo) -> User:
    """Get existing user or create new user from Google user info"""
    # Check if user exists
    user = db.query(User).filter(User.google_id == google_user_info.google_id).first()

    if user:
        # Update user info if changed
        if (user.email != google_user_info.email or
            user.name != google_user_info.name or
            user.profile_picture != google_user_info.profile_picture):

            user.email = google_user_info.email
            user.name = google_user_info.name
            user.profile_picture = google_user_info.profile_picture
            db.commit()
            db.refresh(user)
    else:
        # Create new user
        user = User(
            google_id=google_user_info.google_id,
            email=google_user_info.email,
            name=google_user_info.name,
            profile_picture=google_user_info.profile_picture
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return user


def create_tokens_for_user(user: User) -> Token:
    """Create access and refresh tokens for user"""
    access_token = create_access_token(
        data={"user_id": user.id, "google_id": user.google_id}
    )
    refresh_token = create_refresh_token(
        data={"user_id": user.id, "google_id": user.google_id}
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=user
    )
