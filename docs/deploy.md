# 部署说明

本文档带你从 0 到 1 完成 叠鱼 生产环境部署。

## 1. 准备环境

服务器需要预装 Docker Engine 与 Docker Compose plugin。MySQL 与 Redis 使用外部服务（如阿里云 RDS、托管 Redis），`deploy/docker-compose.yml` 不会创建这两个容器。

在仓库根目录新建或编辑 `.env`，填入生产配置：

```bash
# 复制当前 .env 作为参考，生产环境务必修改敏感项
vim .env
```

## 2. 关键环境变量

| 变量 | 说明 | 建议值 / 示例 |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | Django 使用的 settings 模块 | `pisces_business.settings.prod` |
| `DJANGO_SECRET_KEY` | Django 安全密钥 | 随机 50+ 位字符串 |
| `DJANGO_DEBUG` | 调试模式开关 | `False` |
| `DJANGO_ALLOWED_HOSTS` | 允许访问的 Host，逗号分隔 | `your-domain.com,服务器IP` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | 可信 CSRF 来源，**必须带 scheme** | `https://your-domain.com,http://服务器IP:8003` |
| `DJANGO_SERVE_STATIC_FILES` | 无 Nginx 时由 Django 直接提供静态文件 | `True` / `False`（接入 Nginx/CDN 后） |
| `DJANGO_SERVE_MEDIA_FILES` | 无 Nginx 时由 Django 直接提供媒体文件 | `True` / `False`（接入 OSS/Nginx 后） |
| `DJANGO_COOKIE_SECURE` | Cookie 仅通过 HTTPS 传输 | `False`（HTTP 直连）/ `True`（HTTPS） |
| `DB_ENGINE` | 数据库引擎 | `mysql` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | MySQL 连接信息 | 按实际 RDS 填写 |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | Celery 使用的 Redis | `redis://host:6379/0` |
| `AUTH_VERIFICATION_REDIS_URL` | 验证码缓存 Redis | `redis://host:6379/1` |
| `DJANGO_SUPERUSER_USERNAME` / `EMAIL` / `PASSWORD` | 首次启动自动创建超级管理员 | 按需填写 |
| `APP_PORT` | 宿主机映射端口 | `8003`（容器内部仍为 `8000`） |
| `USE_THIRD_PARTY_SERVICES` | 是否启用阿里云短信、邮件等第三方服务 | `False`（测试）/ `True`（生产，需补齐阿里云变量） |

!!! warning "安全提醒"

```
- `DJANGO_CSRF_TRUSTED_ORIGINS` 不能配置为 `*`，必须是完整的协议 + 域名。
- HTTP 直连访问时，`DJANGO_COOKIE_SECURE` 必须为 `False`，否则登录/注册会提示 CSRF cookie 缺失。
- 临时测试可将 `DJANGO_ALLOWED_HOSTS` 设为 `*`，生产环境请使用具体域名。
```

## 3. 构建并启动

运行部署检查，确认必填变量已就绪：

```bash
make deploy-check
```

构建并启动服务：

```bash
docker compose -f deploy/docker-compose.yml up -d --build
```

首次启动后执行一次性初始化：

```bash
docker compose -f deploy/docker-compose.yml exec web python manage.py migrate --noinput
docker compose -f deploy/docker-compose.yml exec web python manage.py ensure_superuser
docker compose -f deploy/docker-compose.yml exec web python manage.py collectstatic --noinput
```

访问 `http://服务器IP:8003` 或你配置的域名即可。

## 4. 常用运维命令

```bash
# 查看运行状态
docker compose -f deploy/docker-compose.yml ps

# 实时查看日志
docker compose -f deploy/docker-compose.yml logs -f web worker

# 生产环境检查
docker compose -f deploy/docker-compose.yml exec web python manage.py check --deploy

# 重启服务
docker compose -f deploy/docker-compose.yml restart web worker

# 更新镜像后重新拉取并启动
docker compose -f deploy/docker-compose.yml pull web worker
docker compose -f deploy/docker-compose.yml up -d --remove-orphans
```

## 5. 常见问题

- **CSRF cookie 缺失**：检查 `DJANGO_COOKIE_SECURE` 是否与当前访问协议一致。
- **静态/媒体资源 404**：确认 `collectstatic` 已执行，且 `.env` 中对应服务开关未关闭。
- **数据库连接失败**：确认安全组允许服务器访问 `DB_HOST`，且 `DB_ENGINE=mysql`。
- **第三方服务报错**：测试环境建议设置 `USE_THIRD_PARTY_SERVICES=False`。
- **超级管理员未创建**：确认已配置 `DJANGO_SUPERUSER_*`，同名用户已存在时命令会跳过。
