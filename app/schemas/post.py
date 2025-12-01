from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.schemas.user import UserBasicInfo


class PostBase(BaseModel):
    caption: Optional[str] = None


class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    caption: Optional[str] = None


class PostResponse(PostBase):
    id: int
    author_id: int
    author: UserBasicInfo
    image_url: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    likes_count: int = 0
    comments_count: int = 0
    is_liked: bool = False
    is_bookmarked: bool = False

    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    posts: list[PostResponse]
    total: int
    page: int
    page_size: int
    has_more: bool
