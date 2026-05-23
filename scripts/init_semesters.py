"""初始化年级学期数据（一年级上学期 ~ 高三下学期）"""
import asyncio, sys
sys.path.insert(0, '/app')

from app.db.base import AsyncSessionLocal
from app.models.score import Semester, Score
from sqlalchemy import select, delete

# year 字段存年级编号（1-12），term 存上/下
# 显示: 1=一年级, 2=二年级, ..., 6=六年级, 7=初一, 8=初二, 9=初三, 10=高一, 11=高二, 12=高三
SEMESTERS = [
    {"year": g, "term": t}
    for g in range(1, 13)
    for t in ["上", "下"]
]


async def main():
    async with AsyncSessionLocal() as db:
        # 清除旧数据（先删成绩，再删学期）
        await db.execute(delete(Score))
        await db.execute(delete(Semester))
        await db.commit()

        for item in SEMESTERS:
            db.add(Semester(**item))
        await db.commit()
        print("✅ 年级学期初始化完成（一年级上 ~ 高三下，共24个学期）")


asyncio.run(main())
