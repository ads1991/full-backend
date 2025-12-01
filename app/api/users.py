from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.follow import Follow
from app.schemas.user import UserProfile, UserBasicInfo, UserUpdate
from app.utils.security import get_current_user, get_optional_user
from typing import List, Optional

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfile)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's profile with statistics"""
    # Get counts
    followers_count = db.query(func.count(Follow.id)).filter(
        Follow.following_id == current_user.id
    ).scalar()

    following_count = db.query(func.count(Follow.id)).filter(
        Follow.follower_id == current_user.id
    ).scalar()

    posts_count = db.query(func.count(Post.id)).filter(
        Post.author_id == current_user.id
    ).scalar()

    return UserProfile(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        profile_picture=current_user.profile_picture,
        bio=current_user.bio,
        created_at=current_user.created_at,
        followers_count=followers_count or 0,
        following_count=following_count or 0,
        posts_count=posts_count or 0,
        is_following=False
    )


@router.get("/search", response_model=List[UserProfile])
async def search_users(
    query: str = "",
    db: Session = Depends(get_db),
    limit: int = 20
):
    """Search users by name or email. Pass empty string to get all users."""
    if not query or query.strip() == "":
        # Return all users for recommendations
        users = db.query(User).order_by(User.id).limit(limit).all()
    else:
        users = db.query(User).filter(
            (User.name.ilike(f"%{query}%")) | (User.email.ilike(f"%{query}%"))
        ).order_by(User.id).limit(limit).all()

    # Convert to UserProfile with counts
    result = []
    for user in users:
        followers_count = db.query(func.count(Follow.id)).filter(
            Follow.following_id == user.id
        ).scalar() or 0

        following_count = db.query(func.count(Follow.id)).filter(
            Follow.follower_id == user.id
        ).scalar() or 0

        posts_count = db.query(func.count(Post.id)).filter(
            Post.author_id == user.id
        ).scalar() or 0

        result.append(UserProfile(
            id=user.id,
            name=user.name,
            email=user.email,
            profile_picture=user.profile_picture,
            bio=user.bio,
            created_at=user.created_at,
            followers_count=followers_count,
            following_count=following_count,
            posts_count=posts_count,
            is_following=False
        ))

    return result


@router.get("/{user_id}", response_model=UserProfile)
async def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get user profile by ID"""
    # Get user
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Get counts
    followers_count = db.query(func.count(Follow.id)).filter(
        Follow.following_id == user_id
    ).scalar()

    following_count = db.query(func.count(Follow.id)).filter(
        Follow.follower_id == user_id
    ).scalar()

    posts_count = db.query(func.count(Post.id)).filter(
        Post.author_id == user_id
    ).scalar()

    # Check if current user is following this user
    is_following = False
    if current_user and current_user.id != user_id:
        follow_exists = db.query(Follow).filter(
            Follow.follower_id == current_user.id,
            Follow.following_id == user_id
        ).first()
        is_following = follow_exists is not None

    return UserProfile(
        id=user.id,
        name=user.name,
        email=user.email,
        profile_picture=user.profile_picture,
        bio=user.bio,
        created_at=user.created_at,
        followers_count=followers_count or 0,
        following_count=following_count or 0,
        posts_count=posts_count or 0,
        is_following=is_following
    )


@router.put("/me", response_model=UserProfile)
async def update_my_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user's profile"""
    if user_update.name is not None:
        current_user.name = user_update.name
    if user_update.bio is not None:
        current_user.bio = user_update.bio
    if user_update.profile_picture is not None:
        current_user.profile_picture = user_update.profile_picture

    db.commit()
    db.refresh(current_user)

    # Get counts
    followers_count = db.query(func.count(Follow.id)).filter(
        Follow.following_id == current_user.id
    ).scalar()

    following_count = db.query(func.count(Follow.id)).filter(
        Follow.follower_id == current_user.id
    ).scalar()

    posts_count = db.query(func.count(Post.id)).filter(
        Post.author_id == current_user.id
    ).scalar()

    return UserProfile(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        profile_picture=current_user.profile_picture,
        bio=current_user.bio,
        created_at=current_user.created_at,
        followers_count=followers_count or 0,
        following_count=following_count or 0,
        posts_count=posts_count or 0,
        is_following=False
    )


@router.get("/{user_id}/followers", response_model=List[UserProfile])
async def get_user_followers(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0
):
    """Get list of user's followers with follow status"""
    followers = db.query(User).join(
        Follow, Follow.follower_id == User.id
    ).filter(
        Follow.following_id == user_id
    ).order_by(User.id).limit(limit).offset(offset).all()

    result = []
    for follower in followers:
        followers_count = db.query(func.count(Follow.id)).filter(
            Follow.following_id == follower.id
        ).scalar() or 0

        following_count = db.query(func.count(Follow.id)).filter(
            Follow.follower_id == follower.id
        ).scalar() or 0

        posts_count = db.query(func.count(Post.id)).filter(
            Post.author_id == follower.id
        ).scalar() or 0

        # Check if current user follows this follower
        is_following = False
        if current_user.id != follower.id:
            follow_exists = db.query(Follow).filter(
                Follow.follower_id == current_user.id,
                Follow.following_id == follower.id
            ).first()
            is_following = follow_exists is not None

        result.append(UserProfile(
            id=follower.id,
            name=follower.name,
            email=follower.email,
            profile_picture=follower.profile_picture,
            bio=follower.bio,
            created_at=follower.created_at,
            followers_count=followers_count,
            following_count=following_count,
            posts_count=posts_count,
            is_following=is_following
        ))

    return result


@router.get("/{user_id}/following", response_model=List[UserProfile])
async def get_user_following(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0
):
    """Get list of users that this user is following with follow status"""
    following = db.query(User).join(
        Follow, Follow.following_id == User.id
    ).filter(
        Follow.follower_id == user_id
    ).order_by(User.id).limit(limit).offset(offset).all()

    result = []
    for followed_user in following:
        followers_count = db.query(func.count(Follow.id)).filter(
            Follow.following_id == followed_user.id
        ).scalar() or 0

        following_count = db.query(func.count(Follow.id)).filter(
            Follow.follower_id == followed_user.id
        ).scalar() or 0

        posts_count = db.query(func.count(Post.id)).filter(
            Post.author_id == followed_user.id
        ).scalar() or 0

        # Check if current user follows this user
        is_following = False
        if current_user.id != followed_user.id:
            follow_exists = db.query(Follow).filter(
                Follow.follower_id == current_user.id,
                Follow.following_id == followed_user.id
            ).first()
            is_following = follow_exists is not None

        result.append(UserProfile(
            id=followed_user.id,
            name=followed_user.name,
            email=followed_user.email,
            profile_picture=followed_user.profile_picture,
            bio=followed_user.bio,
            created_at=followed_user.created_at,
            followers_count=followers_count,
            following_count=following_count,
            posts_count=posts_count,
            is_following=is_following
        ))

    return result
