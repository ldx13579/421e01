from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

class AdminLogin(BaseModel):
    username: str = Field(..., min_length=1, max_length=50, description="管理员用户名")
    password: str = Field(..., min_length=1, max_length=50, description="管理员密码")

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="分类名称")
    description: Optional[str] = Field(None, max_length=255, description="分类描述")

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="分类名称")
    description: Optional[str] = Field(None, max_length=255, description="分类描述")

class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class AnnouncementBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="公告标题")
    content: str = Field(..., min_length=1, description="公告内容")
    category_id: int = Field(..., gt=0, description="分类ID")
    is_published: bool = Field(True, description="是否发布")
    is_public: bool = Field(True, description="是否公开")

class AnnouncementCreate(AnnouncementBase):
    pass

class AnnouncementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200, description="公告标题")
    content: Optional[str] = Field(None, min_length=1, description="公告内容")
    category_id: Optional[int] = Field(None, gt=0, description="分类ID")
    is_published: Optional[bool] = Field(None, description="是否发布")
    is_public: Optional[bool] = Field(None, description="是否公开")

class AnnouncementResponse(AnnouncementBase):
    id: int
    publisher_id: int
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None

    class Config:
        from_attributes = True

class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[AnnouncementResponse]
