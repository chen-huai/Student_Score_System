from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.base import engine, Base, AsyncSessionLocal
from app.db.init_data import init_db
from app import models  # noqa: F401 确保所有表注册到 Base.metadata
from app.routers import auth, users, roles, schools, scores, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时统一建表并初始化超管/角色/权限
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await init_db(session)
    yield


app = FastAPI(
    title="Student Score System Backend",
    description="认证 & 用户 & 学校班级 & 成绩 & 报表 统一后端服务",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(roles.router)
app.include_router(schools.router)
app.include_router(scores.router)
app.include_router(reports.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "backend"}
