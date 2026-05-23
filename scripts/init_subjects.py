"""
初始化默认学科数据
运行：docker compose exec score-service python /app/scripts/init_subjects.py
"""
import asyncio
import sys
sys.path.insert(0, '/app')

from app.db.base import AsyncSessionLocal
from app.models.score import Subject
from sqlalchemy import select

DEFAULT_SUBJECTS = [
    {"name": "语文", "category": "文科", "applicable_grades": list(range(1, 13))},
    {"name": "数学", "category": "理科", "applicable_grades": list(range(1, 13))},
    {"name": "英语", "category": "综合", "applicable_grades": list(range(1, 13))},
    {"name": "物理", "category": "理科", "applicable_grades": list(range(8, 13))},
    {"name": "化学", "category": "理科", "applicable_grades": list(range(9, 13))},
    {"name": "生物", "category": "理科", "applicable_grades": list(range(7, 13))},
    {"name": "历史", "category": "文科", "applicable_grades": list(range(7, 13))},
    {"name": "地理", "category": "文科", "applicable_grades": list(range(7, 13))},
    {"name": "政治", "category": "文科", "applicable_grades": list(range(7, 13))},
    {"name": "体育", "category": "综合", "applicable_grades": list(range(1, 13))},
    {"name": "音乐", "category": "综合", "applicable_grades": list(range(1, 7))},
    {"name": "美术", "category": "综合", "applicable_grades": list(range(1, 7))},
]


async def main():
    async with AsyncSessionLocal() as db:
        for item in DEFAULT_SUBJECTS:
            existing = await db.scalar(select(Subject).where(Subject.name == item["name"]))
            if not existing:
                db.add(Subject(**item))
        await db.commit()
        print("✅ 学科初始化完成")


asyncio.run(main())
