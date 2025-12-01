from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, not_
from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.follow import Follow
from app.models.like import Like
from app.models.bookmark import Bookmark
from app.models.comment import Comment
from app.schemas.post import PostResponse, PostListResponse
from app.schemas.user import UserBasicInfo
from app.utils.security import get_current_user
from typing import Optional

router = APIRouter(prefix="/feed", tags=["Feed"])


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


@router.get("/home", response_model=PostListResponse)
async def get_home_feed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = 1,
    page_size: int = 20
):
    """
    Get home feed - posts from users that current user follows

    Returns posts in reverse chronological order
    """
    # Get IDs of users that current user follows
    following_ids = db.query(Follow.following_id).filter(
        Follow.follower_id == current_user.id
    ).subquery()

    # Get posts from followed users
    offset = (page - 1) * page_size
    posts_query = db.query(Post).filter(
        Post.author_id.in_(following_ids)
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


@router.get("/explore", response_model=PostListResponse)
async def get_explore_feed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = 1,
    page_size: int = 20
):
    """
    Get explore feed - posts from users that current user does NOT follow

    Returns posts in reverse chronological order, excluding current user's own posts
    """
    # Get IDs of users that current user follows
    following_ids_query = db.query(Follow.following_id).filter(
        Follow.follower_id == current_user.id
    )
    following_ids = [row[0] for row in following_ids_query.all()]

    # Get posts from users NOT followed (and not from current user)
    offset = (page - 1) * page_size
    posts_query = db.query(Post).filter(
        and_(
            not_(Post.author_id.in_(following_ids)) if following_ids else True,
            Post.author_id != current_user.id
        )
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


@router.get("/bookmarks", response_model=PostListResponse)
async def get_bookmarked_posts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = 1,
    page_size: int = 20
):
    """
    Get bookmarked posts for current user

    Returns posts in reverse chronological order of bookmark creation
    """
    offset = (page - 1) * page_size

    # Get bookmarked posts
    bookmarks_query = db.query(Post).join(
        Bookmark, Bookmark.post_id == Post.id
    ).filter(
        Bookmark.user_id == current_user.id
    ).order_by(desc(Bookmark.created_at))

    total = bookmarks_query.count()
    posts = bookmarks_query.limit(page_size).offset(offset).all()

    post_responses = [get_post_response(post, current_user, db) for post in posts]

    return PostListResponse(
        posts=post_responses,
        total=total,
        page=page,
        page_size=page_size,
        has_more=total > (page * page_size)
    )
