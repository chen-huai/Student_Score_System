# 学生成绩管理系统

前后端分离 | Vue3 + FastAPI 统一后端 | 企业级 RBAC | 响应式 Web

## Docker 部署步骤

### 前置条件

- 已安装并启动 Docker（Docker Desktop 或 Docker Engine + Compose v2）
- 本机 `80` 端口、`5433` 端口未被占用

### 1. 进入项目目录

```bash
cd Student_Score_System
```

所有 `docker compose` 命令都在 `docker-compose.yml` 所在目录执行，因为构建上下文、`.env` 和挂载路径都是相对该目录解析的。

### 2. 准备环境变量

```bash
cp .env.example .env
# 按需编辑 .env，修改数据库密码、JWT 密钥等
```

当前默认配置为**单个 PostgreSQL 容器 + 单个数据库 + 单个统一后端服务**：

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password
DB_NAME=student_score

DATABASE_URL=postgresql+asyncpg://postgres:your_secure_password@postgres:5432/student_score
REDIS_URL=redis://redis:6379/0
```

认证、学校、成绩、报表四个模块已合并到同一个 `backend` 服务，共用 `student_score` 数据库，服务启动时自动建表。

### 3. 构建并启动所有服务

```bash
docker compose up -d --build
```

首次执行会拉取 `postgres:16-alpine`、`redis:7-alpine`、`nginx:alpine` 等镜像并构建前后端镜像，耗时几分钟。数据卷 `postgres-data` 为空时，PostgreSQL 会自动创建 `student_score` 数据库。

### 4. 检查服务状态

```bash
docker compose ps
docker compose logs -f backend
```

正常时 `postgres`、`redis` 应为 `healthy`，其余服务为 `Up`。`backend` 启动时会自动建表并创建超级管理员账号和内置角色权限。

### 5. 初始化学科和学期数据（首次必须执行一次）

```bash
docker compose cp scripts/init_subjects.py backend:/app/init_subjects.py
docker compose cp scripts/init_semesters.py backend:/app/init_semesters.py
docker compose exec backend python /app/init_subjects.py
docker compose exec backend python /app/init_semesters.py
```

- `init_subjects.py`：创建默认 12 个学科（语文、数学、英语等），可重复执行
- `init_semesters.py`：创建一年级上～高三下共 24 个学期；**会先清空 `scores` 和 `semesters` 表**，只在全新环境执行一次

### 6. 访问系统

打开 `http://localhost`，使用默认超管账号登录（见下方“默认账号”），然后在「用户管理」「学校管理」中创建教师、学生、班级并绑定关系。

### 从旧版本升级 / 重建

代码更新后：

```bash
# 重新构建有改动的服务镜像并重启
docker compose up -d --build

# 或只重建指定服务
docker compose up -d --build backend
```

如需彻底重建（清空所有数据卷，重新初始化）：

```bash
docker compose down -v
docker compose up -d --build
# 然后重新执行第 5 步初始化脚本
```

### 常见问题：数据库 `student_score` 不存在 / 残留旧数据库

PostgreSQL 的 `POSTGRES_DB` 只在**空数据卷首次初始化**时生效。如果之前运行过旧版本，Docker 卷可能残留旧库（`auth_db`、`school_db`、`score_db`）或旧卷（`postgres-auth-data`、`postgres-school-data`、`postgres-score-data`），导致后端报 `database "student_score" does not exist` 或数据库列表里出现多个旧库。处理方式：

```bash
# 方式一：彻底清理后重新初始化（会删除所有数据）
docker compose down -v
docker volume rm student_score_system_postgres-auth-data \
                  student_score_system_postgres-school-data \
                  student_score_system_postgres-score-data
docker compose up -d --build

# 方式二：保留当前数据，仅删除残留旧库与旧卷
docker volume rm student_score_system_postgres-auth-data \
                  student_score_system_postgres-school-data \
                  student_score_system_postgres-score-data
docker compose exec postgres sh -c \
  'psql -U postgres -c "DROP DATABASE IF EXISTS auth_db;" -c "DROP DATABASE IF EXISTS school_db;" -c "DROP DATABASE IF EXISTS score_db;"'
```

如果只是卷已存在但没有 `student_score` 库，也可以直接创建后重启后端：

```bash
docker compose exec postgres psql -U postgres -c "CREATE DATABASE student_score;"
docker compose up -d --force-recreate backend
```

### 确认当前只有一个数据库

```bash
docker compose config --volumes      # 应只有 postgres-data、redis-data
docker compose exec postgres psql -U postgres -c "\l"
# 业务库应只有 student_score
```

## 访问地址

### 前端

| 地址 | 说明 |
|------|------|
| http://localhost | Web 前端（PC / 手机响应式） |

### 后端 API 文档（Swagger UI）

| 地址 | 说明 |
|------|------|
| http://localhost/api/auth/docs | 统一后端全部接口（认证 / 用户 / 权限 / 学校 / 班级 / 成绩 / 报表） |

### 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 超级管理员 | `admin` | `Admin@123456` |

> 登录后可在「用户管理」中创建教师和学生账号，并分配对应角色。

## 核心接口速查

> 所有接口（除登录/注册外）需在请求头携带：`Authorization: Bearer <token>`

### 认证

```
POST /api/auth/auth/login       登录（返回 access_token / refresh_token）
POST /api/auth/auth/register    注册
POST /api/auth/auth/refresh     刷新 Token
GET  /api/auth/auth/me          获取当前用户信息
```

### 用户 / 角色管理

```
GET  /api/auth/users                        用户列表
POST /api/auth/users/{id}/roles             分配角色
GET  /api/auth/roles                        角色列表
POST /api/auth/roles                        创建角色
PUT  /api/auth/roles/{id}/permissions       设置角色权限
GET  /api/auth/roles/permissions            所有权限列表
```

### 学校 / 班级

```
GET  /api/school/schools                        学校列表
POST /api/school/schools                        创建学校
GET  /api/school/schools/{id}/classes           班级列表
POST /api/school/schools/{id}/classes           创建班级
POST /api/school/classes/{id}/students          学生加入班级
GET  /api/school/classes/{id}/students          班级学生列表
POST /api/school/teachers/{id}/schools          教师绑定学校
```

### 成绩

```
GET  /api/score/subjects                        学科列表
GET  /api/score/semesters                       学期列表
POST /api/score/scores                          录入单条成绩
POST /api/score/scores/batch                    批量录入成绩
GET  /api/score/scores/student/{student_id}     查询学生成绩
GET  /api/score/scores/class/{class_id}         查询班级成绩
PUT  /api/score/scores/{id}                     更新成绩
```

### 报表

```
GET /api/report/reports/student/{student_id}    学生报表（折线图/平均分/雷达图/排名趋势）
GET /api/report/reports/class/{class_id}        班级报表（均分/分布/学生排行）

# 可追加 ?semester_id=xxx 筛选特定学期
```

## 服务架构

| 服务 | 端口 | 职责 |
|------|------|------|
| nginx | 80 | API 网关 + 前端静态资源 |
| backend | 8000（内部） | 统一后端：认证 + 用户 + 动态RBAC + 学校/班级/教师 + 成绩录入与查询 + 统计报表 |
| frontend | - | Vue3 响应式前端 |
| postgres | 5433 | PostgreSQL 16（数据库 `student_score`） |
| redis | 6379（内部） | 缓存 |

> 前端仍按 `/api/auth/`、`/api/school/`、`/api/score/`、`/api/report/` 访问，nginx 会去掉前缀后转发到统一 `backend` 服务。

## 角色说明

| 角色 | 权限 |
|------|------|
| super_admin | 全平台所有权限 |
| school_admin | 本校管理、教师管理、报表 |
| teacher | 成绩录入、班级报表 |
| student | 查看个人成绩和报表 |

> 支持后台动态新增角色，无需改代码

## 开发模式（热重载）

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

开发模式额外暴露了后端 `8000`、前端 `5173`、Redis `6379`、PostgreSQL `5433` 端口，并挂载源码目录实现热重载。

## 常用命令

```bash
# 查看所有服务状态
docker compose ps

# 查看某服务日志
docker compose logs -f backend

# 重新构建所有镜像并启动
docker compose up -d --build

# 只重建并重启某个服务
docker compose up -d --build --force-recreate backend

# 停止服务（保留数据）
docker compose down

# 停止并清除所有数据卷（慎用，数据不可恢复）
docker compose down -v

# 进入数据库
docker compose exec postgres psql -U postgres -d student_score
```
