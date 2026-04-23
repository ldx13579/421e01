from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)

scheduler: Optional[AsyncIOScheduler] = None

def get_scheduler() -> AsyncIOScheduler:
    global scheduler
    if scheduler is None:
        scheduler = AsyncIOScheduler()
    return scheduler

async def publish_announcement(announcement_id: int):
    from database import SessionLocal
    from models import Announcement
    
    db = SessionLocal()
    try:
        announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
        if announcement and not announcement.is_published:
            announcement.is_published = True
            announcement.scheduled_publish_at = None
            db.commit()
            logger.info(f"定时发布公告成功: announcement_id={announcement_id}")
        else:
            logger.warning(f"公告不存在或已发布: announcement_id={announcement_id}")
    except Exception as e:
        logger.error(f"定时发布公告失败: announcement_id={announcement_id}, error={str(e)}")
        db.rollback()
    finally:
        db.close()

def schedule_announcement(announcement_id: int, publish_time: datetime):
    s = get_scheduler()
    
    job_id = f"announcement_{announcement_id}"
    
    existing_job = s.get_job(job_id)
    if existing_job:
        s.remove_job(job_id)
        logger.info(f"移除旧的定时任务: job_id={job_id}")
    
    if publish_time > datetime.utcnow():
        s.add_job(
            publish_announcement,
            trigger=DateTrigger(run_date=publish_time),
            id=job_id,
            args=[announcement_id],
            replace_existing=True
        )
        logger.info(f"添加定时任务: announcement_id={announcement_id}, publish_time={publish_time}")
    else:
        logger.warning(f"定时发布时间已过期: announcement_id={announcement_id}, publish_time={publish_time}")

def cancel_scheduled_announcement(announcement_id: int):
    s = get_scheduler()
    job_id = f"announcement_{announcement_id}"
    
    job = s.get_job(job_id)
    if job:
        s.remove_job(job_id)
        logger.info(f"取消定时任务: job_id={job_id}")
        return True
    return False

def start_scheduler():
    s = get_scheduler()
    if not s.running:
        s.start()
        logger.info("定时任务调度器已启动")

def shutdown_scheduler():
    s = get_scheduler()
    if s.running:
        s.shutdown()
        logger.info("定时任务调度器已关闭")
