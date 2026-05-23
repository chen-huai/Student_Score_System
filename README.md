# 学生成绩管理系统

微服务架构 | Vue3 + FastAPI | 企业级 RBAC | 响应式 Web

## 快速启动

```bash
# 1. 复制环境配置
cp .env.example .env
# 编辑 .env 修改密码等敏感配置（可选）

# 2. 启动所有服务
docker compose up -d

# 3. 初始化学科和学期数据（首次启动执行一次）
docker compose cp scripts/init_subjects.py score-service:/app/init_subjects.py
docker compose cp scripts/init_semesters.py score-service:/app/init_semesters.py
docker compose exec score-service python /app/init_subjects.py
docker compose exec score-service python /app/init_semesters.py
```

## 访问地址

### 前端

| 地址 | 说明 |
|------|------|
| http://localhost | Web 前端（PC / 手机响应式） |

### 后端 API 文档（Swagger UI）

| 地址 | 服务 |
|------|------|
| http://localhost/api/auth/docs | 认证 / 用户 / 权限 |
| http://localhost/api/school/docs | 学校 / 班级 / 教师 |
| http://localhost/api/score/docs | 成绩录入与查询 |
| http://localhost/api/report/docs | 统计报表 |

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
| auth-service | 8001 | 认证 + 用户 + 动态RBAC |
| school-service | 8002 | 学校 + 班级 + 教师关联 |
| score-service | 8003 | 成绩录入与查询 |
| report-service | 8004 | 统计报表 + 图表数据 |
| frontend | - | Vue3 响应式前端 |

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
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

## 常用命令

```bash
# 查看所有服务状态
docker compose ps

# 查看某服务日志
docker compose logs -f auth-service

# 停止服务
docker compose down

# 停止并清除数据卷（慎用）
docker compose down -v
```
