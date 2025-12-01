from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.schemas.user import UserBasicInfo


class CommentBase(BaseModel):
    content: str


class CommentCreate(CommentBase):
    pass


class CommentUpdate(BaseModel):
    content: str


class CommentResponse(CommentBase):
    id: int
    post_id: int
    author_id: int
    author: UserBasicInfo
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
