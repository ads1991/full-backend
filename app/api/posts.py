from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.like import Like
from app.models.bookmark import Bookmark
from app.models.comment import Comment
from app.schemas.post import PostCreate, PostResponse, PostUpdate, PostListResponse
from app.schemas.user import UserBasicInfo
from app.utils.security import get_current_user
from app.utils.validators import validate_and_process_image
from app.services.s3 import s3_service
from typing import Optional, List

router = APIRouter(prefix="/posts", tags=["Posts"])


def get_post_response(post: Post, current_user: Optional[User], db: Session) -> PostResponse:
    """Helper function to create PostResponse with counts and flags"""
    likes_count = db.query(func.count(Like.id)).filter(Like.post_id == post.id).scalar() or 0
    comments_count = db.query(func.count(Comment.id)).filter(Comment.post_id == post.id).scalar() or 0

    is_liked = False
    is_bookmarked = False

    if current_user:
        is_liked = db.query(Like).filter(
            Like.post_id == post.id,
            Like.user_id == current_user.id
        ).first() is not None

        is_bookmarked = db.query(Bookmark).filter(
            Bookmark.post_id == post.id,
            Bookmark.user_id == current_user.id
        ).first() is not None

    return PostResponse(
        id=post.id,
        author_id=post.author_id,
        author=UserBasicInfo(
            id=post.author.id,
            name=post.author.name,
            profile_picture=post.author.profile_picture
        ),
        image_url=post.image_url,
        caption=post.caption,
        created_at=post.created_at,
        updated_at=post.updated_at,
        likes_count=likes_count,
        comments_count=comments_count,
        is_liked=is_liked,
        is_bookmarked=is_bookmarked
    )


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    image: UploadFile = File(...),
    caption: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new post with image upload

    - Validates and uploads image to S3
    - Creates post record in database
    """
    # Validate image and get content
    content = await validate_and_process_image(image)

    # Upload image to S3
    image_url = await s3_service.upload_image(image, current_user.id, content)

    # Create post
    post = Post(
        author_id=current_user.id,
        image_url=image_url,
        caption=caption
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    return get_post_response(post, current_user, db)


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get post by ID"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    return get_post_response(post, current_user, db)


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: int,
    post_update: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update post caption (only by author)"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Check if user is the author
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this post"
        )

    # Update caption
    if post_update.caption is not None:
        post.caption = post_update.caption

    db.commit()
    db.refresh(post)

    return get_post_response(post, current_user, db)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete post (only by author)"""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Check if user is the author
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this post"
        )

    # Delete image from S3
    s3_service.delete_image(post.image_url)

    # Delete post (cascade will handle related records)
    db.delete(post)
    db.commit()

    return None


@router.get("/user/{user_id}", response_model=PostListResponse)
async def get_user_posts(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
    page: int = 1,
    page_size: int = 20
):
    """Get posts by user ID"""
    # Check if user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Get posts with pagination
    offset = (page - 1) * page_size
    posts_query = db.query(Post).filter(
        Post.author_id == user_id
    ).order_by(desc(Post.created_at))

    total = posts_query.count()
    posts = posts_query.limit(page_size).offset(offset).all()

    post_responses = [get_post_response(post, current_user, db) for post in posts]

    return PostListResponse(
        posts=post_responses,
        total=total,
        page=page,
        page_size=page_size,
        has_more=total > (page * page_size)
    )
