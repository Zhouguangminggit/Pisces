<p align="center">
  <img src="assets/banner.png" alt="dieyu" width="100%">
</p>

<p align="center"><strong>叠鱼</strong></p>

<p align="center">
  <img alt="Python 3.10-3.13" src="https://img.shields.io/badge/Python-3.10--3.13-3776AB">
  <img alt="Django 4.2" src="https://img.shields.io/badge/Django-4.2-0C4B33">
  <img alt="Celery 5" src="https://img.shields.io/badge/Celery-5-37814A">
  <img alt="Redis 6+" src="https://img.shields.io/badge/Redis-6%2B-DC382D">
  <img alt="MySQL 8" src="https://img.shields.io/badge/MySQL-8-4479A1">
  <img alt="uv" src="https://img.shields.io/badge/deps-uv-DE5FE9">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED">
  <img alt="Quality CI" src="https://img.shields.io/badge/CI-quality_passed-2088FF">
  <img alt="macOS" src="https://img.shields.io/badge/macOS-supported-000000">
  <img alt="Windows" src="https://img.shields.io/badge/Windows-supported-0078D4">
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-blue">
</p>

[中文](README.md) | [English](README.en.md)

## 核心模块

1. **用户体系** — 注册登录、实名认证、信用评分、账号安全
1. **商品模块** — 发布、审核、瑕疵标注、分类管理
1. **交易订单** — 购物车、下单结算、支付、订单跟踪
1. **售后模块** — 仅退款、纠纷处理、极简售后流程
1. **消息通知** — IM 即时聊天、系统通知、交易提醒
1. **标签体系** — 瑕疵类型、商品属性、标签管理
1. **推荐搜索** — 关键词搜索、多维筛选、个性化推荐
1. **运营管理** — Banner、专区、公告、数据看板配置
1. **数据统计** — 用户增长、交易趋势、类目占比、GMV 分析
1. **帮助中心** — FAQ 管理、平台规则、新用户引导

## 快速开始

环境要求：Python 3.10～3.13、uv。本地默认使用 SQLite，生产环境支持 MySQL 和 Redis。

```bash
uv python install 3.10
uv python pin 3.10
uv sync --all-groups --locked

# 创建并编辑 .env，配置数据库、Redis 等环境变量
vim .env

uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

访问地址： <http://127.0.0.1:8000/>

管理后台地址： <http://127.0.0.1:8000/admin/>

## 查看文档

在仓库根目录执行：

```bash
make docs-build
```

构建完成后打开 `site/index.html` 即可查看完整文档；

本地开发预览可运行：

```bash
make docs-serve
```

访问 <http://127.0.0.1:8001/>。

## 媒体渠道

关注 叠鱼 在各大平台的官方账号，获取最新动态、教程与使用技巧：

| 平台                                                         | 入口                                                         |
| ------------------------------------------------------------ | ------------------------------------------------------------ |
| <img src="assets/red-book.svg" width="20" alt="小红书"> 小红书 | [访问小红书](https://www.xiaohongshu.com/explore/6a535ffc000000001101b119) |
| <img src="assets/tiktok.svg" width="20" alt="抖音"> 抖音     | [打开抖音](#)                                                |
| <img src="assets/Bilibili.svg" width="20" alt="Bilibili"> Bilibili | [访问 B 站](#)                                               |
| <img src="assets/gongzhonghao.svg" width="20" alt="微信公众号"> 微信公众号 | [扫码关注](assets/author.jpg)                                |

## 参与开源

欢迎 Fork 仓库并提交 Pull Request！建议按以下步骤参与：

1. Fork 本仓库并从最新 `main` 分支创建功能分支。
1. 本地开发完成后运行 `make check`，确保代码格式、类型检查与测试全部通过。
1. 如涉及模型变更，请同时提供迁移文件和对应的 `db/*.sql` 参考脚本。
1. 在 PR 中描述变更动机、主要改动和验证方式。

## 联系作者

如果你有任何建设性意见、使用问题，或希望获取更多项目资料，欢迎通过以下方式联系作者：

- 项目主页：[https://github.com/Zhouguangminggit/pisces-business](https://github.com/Zhouguangminggit/pisces-business)
- 扫码添加作者微信：

<p align="center">
  <img src="assets/author.jpg" alt="作者微信二维码" width="280">
</p>

## License

本项目使用 [MIT License](LICENSE)。
