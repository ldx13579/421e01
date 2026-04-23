from sqlalchemy import create_engine, text
from config import settings

def fix_is_top():
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
    
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE announcements ADD COLUMN is_top INTEGER DEFAULT 0"))
            conn.commit()
            print("添加列 is_top 成功")
        except Exception as e:
            print(f"添加列 is_top 失败或已存在: {e}")
        
        try:
            result = conn.execute(text("PRAGMA table_info(announcements)"))
            columns = result.fetchall()
            print("\n当前 announcements 表的列:")
            for col in columns:
                print(f"  {col[1]}: {col[2]} (default: {col[4]})")
        except Exception as e:
            print(f"获取表信息失败: {e}")
    
    print("\n完成")

if __name__ == "__main__":
    fix_is_top()
