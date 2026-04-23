from sqlalchemy import create_engine, text
from config import settings

def check_database():
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
    
    with engine.connect() as conn:
        print("=== 查看 announcements 表数据 ===")
        result = conn.execute(text("SELECT id, title, content, is_top, view_count FROM announcements"))
        rows = result.fetchall()
        for row in rows:
            print(f"\nID: {row[0]}")
            print(f"  标题: {row[1]}")
            print(f"  内容: {row[2]}")
            print(f"  置顶: {row[3]}")
            print(f"  阅读数: {row[4]}")
        
        print("\n\n=== 尝试 LIKE 查询 ===")
        test_keywords = ["普通", "重要", "公告"]
        for keyword in test_keywords:
            result = conn.execute(text("SELECT id, title FROM announcements WHERE title LIKE :keyword OR content LIKE :keyword"), {"keyword": f"%{keyword}%"})
            rows = result.fetchall()
            print(f"\n关键词 '{keyword}': 找到 {len(rows)} 条")
            for row in rows:
                print(f"  ID: {row[0]}, 标题: {row[1]}")

if __name__ == "__main__":
    check_database()
