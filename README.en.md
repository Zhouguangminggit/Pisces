<p align="center">
  <img src="assets/banner-en.png" alt="" width="100%">
</p>

<p align="center"><strong>Pisces</strong></p>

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

[中文](README.md) | English

# Pisces

Pisces is a Django business development framework for AI and Agent scenarios. It unifies
project structure, engineering quality, authentication, asynchronous tasks, admin, and
deployment conventions, so you can focus on building products.

## Quick start

Requirements: Python 3.10 through 3.13 and uv. Production uses MySQL 8.x and Redis 6+;
local development defaults to SQLite.

```bash
# Install uv if needed
python -m pip install uv

# Install and select a supported Python version
uv python install 3.10
uv python pin 3.10

# Install runtime and development dependencies from the lockfile
uv sync --all-groups --locked

# Create and edit .env for database / Redis settings
vim .env

# Prepare the database and create an admin user
uv run python manage.py migrate
uv run python manage.py createsuperuser

# Start the development server
uv run python manage.py runserver
```



Open <http://127.0.0.1:8000/>. 



Django Admin is available at <http://127.0.0.1:8000/admin/>.



## Documentation



To build the docs locally, run:

```bash
make docs-build
```

Then open `site/index.html` in your browser. 



For live preview during development:

```bash
make docs-serve
```

Visit <http://127.0.0.1:8001/>.



## Media channels

Follow Pisces on official accounts across platforms for updates, tutorials, and tips:

| Platform                                                     | Link                                                         |
| ------------------------------------------------------------ | ------------------------------------------------------------ |
| <img src="assets/red-book.svg" width="20" alt="Xiaohongshu"> Xiaohongshu | [Visit Xiaohongshu](https://www.xiaohongshu.com/explore/6a535ffc000000001101b119) |
| <img src="assets/tiktok.svg" width="20" alt="Douyin"> Douyin | [Open Douyin](#)                                             |
| <img src="assets/Bilibili.svg" width="20" alt="Bilibili"> Bilibili | [Visit Bilibili](#)                                          |
| <img src="assets/gongzhonghao.svg" width="20" alt="WeChat Official Account"> WeChat Official Account | [Scan QR code](assets/author.jpg)                            |



## Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository and create a focused branch from the latest `main`.
1. Run `make check` locally and make sure all checks pass before submitting.
1. If your change involves models, include both a migration and a matching `db/*.sql`
   reference script.
1. Describe the motivation, main changes, and verification steps in your pull request.

## Contact

For questions, suggestions, or more project materials, feel free to reach out:

- GitHub: [https://github.com/Zhouguangminggit/pisces-business](https://github.com/Zhouguangminggit/pisces-business)
- Scan the QR code below to add the author on WeChat:

<p align="center">
  <img src="assets/author.jpg" alt="Author WeChat QR code" width="280">
</p>
## License

This project is available under the [MIT License](LICENSE).
