import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse

from apps.catalog.models import Category, DefectLevel, DefectType
from apps.platform_settings.models import (
    FeatureFlag,
    PlatformSetting,
    PurchaseNotice,
    SensitiveWord,
)

pytestmark = pytest.mark.django_db


def test_seed_marketplace_is_idempotent():
    call_command("seed_marketplace")
    call_command("seed_marketplace")

    assert Category.objects.filter(parent=None).count() == 6
    assert DefectLevel.objects.count() == 3
    assert DefectType.objects.count() == 5
    assert PlatformSetting.objects.get().site_name == "叠鱼"
    assert PurchaseNotice.objects.get(is_active=True).version == "1.0"


def test_category_rejects_third_level():
    first = Category.objects.create(name="数码", slug="digital")
    second = Category.objects.create(name="手机", slug="phones", parent=first)
    third = Category(name="智能手机", slug="smartphones", parent=second)

    with pytest.raises(ValidationError):
        third.full_clean()


def test_only_latest_selected_notice_remains_active():
    first = PurchaseNotice.objects.create(
        version="1.0", title="须知", content="第一版", is_active=True
    )
    PurchaseNotice.objects.create(
        version="2.0", title="须知", content="第二版", is_active=True
    )

    first.refresh_from_db()
    assert first.is_active is False


def test_platform_setting_is_singleton_and_cannot_be_deleted():
    PlatformSetting.objects.create(site_name="叠鱼")
    second = PlatformSetting(site_name="新名称")
    second.save()

    assert PlatformSetting.objects.count() == 1
    assert PlatformSetting.objects.get().site_name == "新名称"
    with pytest.raises(ValidationError):
        second.delete()


def test_configuration_preview_requires_staff(client):
    user = get_user_model().objects.create_user(
        username="buyer", email="buyer@example.com", password="secret123"
    )
    client.force_login(user)

    response = client.get(reverse("platform_settings:configuration_preview"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("admin:login"))


def test_staff_configuration_preview_displays_all_foundation_data(client):
    staff = get_user_model().objects.create_user(
        username="operator",
        email="operator@example.com",
        password="secret123",
        is_staff=True,
    )
    Category.objects.create(
        name="已停用数码", slug="disabled-digital", is_enabled=False
    )
    DefectLevel.objects.create(code="minor", name="轻微瑕疵", description="不影响使用")
    DefectType.objects.create(name="划痕")
    PlatformSetting.objects.create(site_name="叠鱼测试站")
    PurchaseNotice.objects.create(
        version="test", title="测试购买须知", content="确认瑕疵", is_active=True
    )
    FeatureFlag.objects.create(key="recommendations", name="推荐功能")
    SensitiveWord.objects.create(word="测试敏感词")
    client.force_login(staff)

    response = client.get(reverse("platform_settings:configuration_preview"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "叠鱼测试站" in content
    assert "已停用数码" in content
    assert "轻微瑕疵" in content
    assert "划痕" in content
    assert "测试购买须知" in content
    assert "推荐功能" in content
    assert "测试敏感词" in content
