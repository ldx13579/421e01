from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import Optional, List
from math import ceil
from datetime import datetime
from database import get_db
from models import Announcement, Category, Admin
from schemas import AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse, PaginatedResponse
from auth import get_current_admin
from scheduler import schedule_announcement, cancel_scheduled_announcement

router = APIRouter(prefix="/announcements", tags=["公告管理"])

@router.post("/", response_model=AnnouncementResponse, summary="新增公告")
def create_announcement(
    announcement: AnnouncementCreate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    category = db.query(Category).filter(Category.id == announcement.category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分类不存在"
        )
    
    is_published = announcement.is_published
    scheduled_publish_at = announcement.scheduled_publish_at
    
    if scheduled_publish_at:
        if scheduled_publish_at <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="定时发布时间必须晚于当前时间"
            )
        is_published = False
    
    db_announcement = Announcement(
        title=announcement.title,
        content=announcement.content,
        category_id=announcement.category_id,
        is_published=is_published,
        is_public=announcement.is_public,
        is_top=announcement.is_top,
        view_count=0,
        scheduled_publish_at=scheduled_publish_at if not is_published else None,
        publisher_id=current_admin.id
    )
    
    db.add(db_announcement)
    db.commit()
    db.refresh(db_announcement)
    
    if scheduled_publish_at and not is_published:
        schedule_announcement(db_announcement.id, scheduled_publish_at)
    
    db_announcement = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(Announcement.id == db_announcement.id).first()
    
    return db_announcement

@router.get("/admin", response_model=PaginatedResponse[AnnouncementResponse], summary="管理员分页查询公告")
def get_admin_announcements(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    category_id: Optional[int] = Query(None, description="分类ID"),
    is_published: Optional[bool] = Query(None, description="是否发布"),
    keyword: Optional[str] = Query(None, description="搜索关键词（标题或内容）"),
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    if category_id:
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )
    
    query = db.query(Announcement).options(joinedload(Announcement.category))
    
    if category_id:
        query = query.filter(Announcement.category_id == category_id)
    if is_published is not None:
        query = query.filter(Announcement.is_published == is_published)
    if keyword:
        query = query.filter(
            or_(
                Announcement.title.contains(keyword),
                Announcement.content.contains(keyword)
            )
        )
    
    total = query.count()
    total_pages = ceil(total / page_size) if total > 0 else 1
    
    announcements = query.order_by(
        Announcement.is_top.desc(),
        Announcement.created_at.desc()
    ).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    
    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=announcements
    )

@router.get("/", response_model=PaginatedResponse[AnnouncementResponse], summary="普通用户查看已发布公告")
def get_public_announcements(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    category_id: Optional[int] = Query(None, description="分类ID"),
    keyword: Optional[str] = Query(None, description="搜索关键词（标题或内容）"),
    db: Session = Depends(get_db)
):
    if category_id:
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )
    
    query = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(
        Announcement.is_published == True,
        Announcement.is_public == True
    )
    
    if category_id:
        query = query.filter(Announcement.category_id == category_id)
    if keyword:
        query = query.filter(
            or_(
                Announcement.title.contains(keyword),
                Announcement.content.contains(keyword)
            )
        )
    
    total = query.count()
    total_pages = ceil(total / page_size) if total > 0 else 1
    
    announcements = query.order_by(
        Announcement.is_top.desc(),
        Announcement.created_at.desc()
    ).offset(
        (page - 1) * page_size
    ).limit(page_size).all()
    
    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=announcements
    )

@router.get("/{announcement_id}", response_model=AnnouncementResponse, summary="获取单个公告详情")
def get_announcement(
    announcement_id: int,
    db: Session = Depends(get_db)
):
    announcement = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(Announcement.id == announcement_id).first()
    
    if not announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="公告不存在"
        )
    
    if not announcement.is_published or not announcement.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该公告未发布或不公开"
        )
    
    announcement.view_count += 1
    db.commit()
    db.refresh(announcement)
    
    return announcement

@router.get("/admin/{announcement_id}", response_model=AnnouncementResponse, summary="管理员获取单个公告详情")
def get_admin_announcement(
    announcement_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    announcement = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(Announcement.id == announcement_id).first()
    
    if not announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="公告不存在"
        )
    
    return announcement

@router.put("/{announcement_id}", response_model=AnnouncementResponse, summary="编辑公告")
def update_announcement(
    announcement_id: int,
    announcement: AnnouncementUpdate,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    db_announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not db_announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="公告不存在"
        )
    
    update_data = announcement.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="至少需要提供一个要更新的字段"
        )
    
    if announcement.category_id and announcement.category_id != db_announcement.category_id:
        category = db.query(Category).filter(Category.id == announcement.category_id).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )
    
    scheduled_publish_at = update_data.get('scheduled_publish_at')
    if scheduled_publish_at:
        if scheduled_publish_at <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="定时发布时间必须晚于当前时间"
            )
        update_data['is_published'] = False
    elif 'scheduled_publish_at' in update_data and scheduled_publish_at is None:
        cancel_scheduled_announcement(announcement_id)
    
    for key, value in update_data.items():
        setattr(db_announcement, key, value)
    
    db.commit()
    db.refresh(db_announcement)
    
    if scheduled_publish_at and not db_announcement.is_published:
        schedule_announcement(db_announcement.id, scheduled_publish_at)
    
    db_announcement = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(Announcement.id == db_announcement.id).first()
    
    return db_announcement

@router.put("/{announcement_id}/top", response_model=AnnouncementResponse, summary="设置/取消公告置顶")
def toggle_top(
    announcement_id: int,
    is_top: bool = Query(..., description="是否置顶"),
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    db_announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not db_announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="公告不存在"
        )
    
    db_announcement.is_top = is_top
    db.commit()
    db.refresh(db_announcement)
    
    db_announcement = db.query(Announcement).options(
        joinedload(Announcement.category)
    ).filter(Announcement.id == db_announcement.id).first()
    
    return db_announcement

@router.delete("/{announcement_id}", summary="删除公告")
def delete_announcement(
    announcement_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    db_announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not db_announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="公告不存在"
        )
    
    cancel_scheduled_announcement(announcement_id)
    
    db.delete(db_announcement)
    db.commit()
    
    return {"message": "公告删除成功"}
