from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
from datetime import datetime
from database import engine, Base, SessionLocal
from models import Admin, Announcement
from auth import get_password_hash
from config import settings
from routers import admin, categories, announcements
from scheduler import start_scheduler, shutdown_scheduler, schedule_announcement

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        default_admin = db.query(Admin).filter(Admin.username == settings.DEFAULT_ADMIN_USERNAME).first()
        if not default_admin:
            password_hash = get_password_hash(settings.DEFAULT_ADMIN_PASSWORD)
            new_admin = Admin(
                username=settings.DEFAULT_ADMIN_USERNAME,
                password_hash=password_hash
            )
            db.add(new_admin)
            db.commit()
            print(f"默认管理员已创建: username={settings.DEFAULT_ADMIN_USERNAME}, password={settings.DEFAULT_ADMIN_PASSWORD}")
        
        start_scheduler()
        
        pending_announcements = db.query(Announcement).filter(
            Announcement.is_published == False,
            Announcement.scheduled_publish_at.isnot(None),
            Announcement.scheduled_publish_at > datetime.utcnow()
        ).all()
        
        for announcement in pending_announcements:
            schedule_announcement(announcement.id, announcement.scheduled_publish_at)
        
        print(f"已加载 {len(pending_announcements)} 个待发布的定时公告")
    finally:
        db.close()
    
    yield
    
    shutdown_scheduler()

app = FastAPI(
    title="校园公告发布与管理系统",
    description="基于FastAPI的校园公告发布与管理系统后端接口",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        message = error["msg"]
        errors.append({"field": field, "message": message})
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "参数校验失败",
            "errors": errors
        }
    )

app.include_router(admin.router, prefix="/api/v1")
app.include_router(categories.router, prefix="/api/v1")
app.include_router(announcements.router, prefix="/api/v1")

@app.get("/health", summary="健康检查")
def health_check():
    return {"status": "healthy"}
