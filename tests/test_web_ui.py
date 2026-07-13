from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
def test_authenticated_header_exposes_account_menu(client: Client) -> None:
    user = get_user_model().objects.create_user(
        username="web-user",
        email="web-user@example.com",
        password="Harness-test-password-2026",
    )
    client.force_login(user)

    response = client.get(reverse("home"))
    content = response.content.decode()

    assert response.status_code == 200
    for route in (
        "accounts:profile",
        "commerce:order_list",
        "commerce:cart_detail",
        "products:my_products",
        "products:favorite_list",
        "messaging:conversation_list",
        "after_sales:refund_list",
        "accounts:address_list",
        "accounts:credit_center",
    ):
        assert reverse(route) in content
    assert "data-user-menu-button" in content
    assert 'method="post"' in content
    assert reverse("admin:index") not in content


@pytest.mark.django_db
def test_staff_header_exposes_admin_link(client: Client) -> None:
    staff = get_user_model().objects.create_user(
        username="web-staff",
        email="web-staff@example.com",
        password="Harness-test-password-2026",
        is_staff=True,
    )
    client.force_login(staff)

    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert f'href="{reverse("admin:index")}"' in response.content.decode()
    assert "管理后台" in response.content.decode()


@pytest.mark.django_db
def test_favorites_and_history_require_login(client: Client) -> None:
    for route in ("products:favorite_list", "products:view_history"):
        response = client.get(reverse(route))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.headers["Location"]


def test_public_templates_do_not_contain_inline_css() -> None:
    root = Path(settings.BASE_DIR)
    template_roots = (root / "templates", root / "apps")
    offenders: list[str] = []
    for template_root in template_roots:
        for path in template_root.rglob("*.html"):
            content = path.read_text(encoding="utf-8")
            if "<style" in content.lower() or "style=" in content.lower():
                offenders.append(str(path.relative_to(root)))
    assert offenders == []
