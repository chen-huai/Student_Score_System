from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.base import engine, Base, AsyncSessionLocal
from app.db.init_data import init_db
from app.routers import auth, users, roles, internal


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时建表并初始化数据
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await init_db(session)
    yield


app = FastAPI(
    title="Auth Service",
    description="认证 & 用户 & RBAC 权限管理服务",
    version="1.0.0",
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
app.include_router(internal.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "auth-service"}
