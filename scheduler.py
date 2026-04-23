from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from database import SessionLocal
from models import Announcement

scheduler = AsyncIOScheduler()

async def publish_scheduled_announcements():
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        scheduled_announcements = db.query(Announcement).filter(
            Announcement.is_published == False,
            Announcement.scheduled_publish_at.isnot(None),
            Announcement.scheduled_publish_at <= now
        ).all()
        
        for announcement in scheduled_announcements:
            announcement.is_published = True
            print(f"定时发布公告: ID={announcement.id}, 标题={announcement.title}")
        
        if scheduled_announcements:
            db.commit()
    except Exception as e:
        print(f"定时发布任务出错: {e}")
        db.rollback()
    finally:
        db.close()

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            publish_scheduled_announcements,
            trigger=IntervalTrigger(minutes=1),
            id="publish_scheduled_announcements",
            replace_existing=True
        )
        scheduler.start()
        print("定时任务调度器已启动，每分钟检查一次定时发布的公告")

def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        print("定时任务调度器已停止")
