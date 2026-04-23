from sqlalchemy import create_engine, text
from config import settings

def migrate_database():
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
    
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE announcements ADD COLUMN is_top BOOLEAN DEFAULT 0"))
            conn.commit()
            print("添加列 is_top 成功")
        except Exception as e:
            print(f"添加列 is_top 失败或已存在: {e}")
        
        try:
            conn.execute(text("ALTER TABLE announcements ADD COLUMN view_count INTEGER DEFAULT 0"))
            conn.commit()
            print("添加列 view_count 成功")
        except Exception as e:
            print(f"添加列 view_count 失败或已存在: {e}")
        
        try:
            conn.execute(text("ALTER TABLE announcements ADD COLUMN scheduled_publish_at DATETIME"))
            conn.commit()
            print("添加列 scheduled_publish_at 成功")
        except Exception as e:
            print(f"添加列 scheduled_publish_at 失败或已存在: {e}")
    
    print("数据库迁移完成")

if __name__ == "__main__":
    migrate_database()
