import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "幂等创建或修复部署环境超级管理员"

    def handle(self, *args, **options) -> None:
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        phone = os.environ.get("DJANGO_SUPERUSER_PHONE", "").strip()

        missing = [
            name
            for name, value in (
                ("DJANGO_SUPERUSER_USERNAME", username),
                ("DJANGO_SUPERUSER_EMAIL", email),
                ("DJANGO_SUPERUSER_PASSWORD", password),
            )
            if not value
        ]
        if missing:
            raise CommandError(f"缺少超级管理员环境变量：{', '.join(missing)}")

        User = get_user_model()

        with transaction.atomic():
            user = User.objects.filter(username=username).first()
            if user is None:
                email_user = User.objects.filter(email=email).first()
                if email_user is not None:
                    raise CommandError(
                        "DJANGO_SUPERUSER_EMAIL 已被其他用户使用，"
                        "请调整 DJANGO_SUPERUSER_USERNAME 或 DJANGO_SUPERUSER_EMAIL。"
                    )
                create_kwargs = {
                    "username": username,
                    "email": email,
                    "password": password,
                }
                if phone:
                    create_kwargs["phone"] = phone
                User.objects.create_superuser(**create_kwargs)
                self.stdout.write(self.style.SUCCESS("超级管理员已创建。"))
                return

            changed_fields: list[str] = []
            for field, value in (
                ("email", email),
                ("is_staff", True),
                ("is_superuser", True),
                ("is_active", True),
            ):
                if getattr(user, field) != value:
                    setattr(user, field, value)
                    changed_fields.append(field)

            if phone and getattr(user, "phone", None) != phone:
                phone_user = (
                    User.objects.filter(phone=phone).exclude(pk=user.pk).first()
                )
                if phone_user is not None:
                    raise CommandError(
                        "DJANGO_SUPERUSER_PHONE 已被其他用户使用，请调整后重试。"
                    )
                user.phone = phone
                changed_fields.append("phone")

            if changed_fields:
                user.save(update_fields=changed_fields)
                self.stdout.write(self.style.SUCCESS("超级管理员已更新。"))
                return

        self.stdout.write("超级管理员已存在，无需更新。")
