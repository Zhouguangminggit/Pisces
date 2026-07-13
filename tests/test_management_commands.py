import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError


@pytest.mark.django_db
def test_ensure_superuser_creates_admin_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("DJANGO_SUPERUSER_USERNAME", "deploy-admin")
    monkeypatch.setenv("DJANGO_SUPERUSER_EMAIL", "deploy-admin@example.com")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "Deploy-password-2026")
    monkeypatch.setenv("DJANGO_SUPERUSER_PHONE", "13900000000")

    call_command("ensure_superuser")

    user = get_user_model().objects.get(username="deploy-admin")
    assert user.email == "deploy-admin@example.com"
    assert user.phone == "13900000000"
    assert user.is_staff is True
    assert user.is_superuser is True
    assert user.check_password("Deploy-password-2026")


@pytest.mark.django_db
def test_ensure_superuser_repairs_existing_admin(monkeypatch) -> None:
    User = get_user_model()
    user = User.objects.create_user(
        username="deploy-admin",
        email="old@example.com",
        password="Original-password-2026",
        is_staff=False,
        is_active=False,
    )
    monkeypatch.setenv("DJANGO_SUPERUSER_USERNAME", "deploy-admin")
    monkeypatch.setenv("DJANGO_SUPERUSER_EMAIL", "deploy-admin@example.com")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "Deploy-password-2026")

    call_command("ensure_superuser")

    user.refresh_from_db()
    assert user.email == "deploy-admin@example.com"
    assert user.is_staff is True
    assert user.is_superuser is True
    assert user.is_active is True
    assert user.check_password("Original-password-2026")


@pytest.mark.django_db
def test_ensure_superuser_requires_environment(monkeypatch) -> None:
    monkeypatch.delenv("DJANGO_SUPERUSER_USERNAME", raising=False)
    monkeypatch.delenv("DJANGO_SUPERUSER_EMAIL", raising=False)
    monkeypatch.delenv("DJANGO_SUPERUSER_PASSWORD", raising=False)

    with pytest.raises(CommandError):
        call_command("ensure_superuser")
