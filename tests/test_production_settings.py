import importlib
import os
import sys


def load_prod_settings(monkeypatch, **env):
    module_name = "pisces_business.settings.prod"
    for key in (
        "DJANGO_COOKIE_SECURE",
        "DJANGO_SESSION_COOKIE_SECURE",
        "DJANGO_CSRF_COOKIE_SECURE",
        "DJANGO_SERVE_MEDIA_FILES",
    ):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    sys.modules.pop(module_name, None)
    return importlib.import_module(module_name)


def test_prod_cookie_secure_defaults_to_http_direct_deploy(monkeypatch) -> None:
    settings = load_prod_settings(monkeypatch)

    assert settings.SESSION_COOKIE_SECURE is False
    assert settings.CSRF_COOKIE_SECURE is False


def test_prod_cookie_secure_can_be_enabled_for_https(monkeypatch) -> None:
    settings = load_prod_settings(monkeypatch, DJANGO_COOKIE_SECURE="True")

    assert settings.SESSION_COOKIE_SECURE is True
    assert settings.CSRF_COOKIE_SECURE is True


def test_prod_cookie_secure_supports_separate_overrides(monkeypatch) -> None:
    settings = load_prod_settings(
        monkeypatch,
        DJANGO_COOKIE_SECURE="False",
        DJANGO_SESSION_COOKIE_SECURE="True",
        DJANGO_CSRF_COOKIE_SECURE="False",
    )

    assert settings.SESSION_COOKIE_SECURE is True
    assert settings.CSRF_COOKIE_SECURE is False


def test_prod_serves_media_files_by_default_for_direct_container_deploy(
    monkeypatch,
) -> None:
    settings = load_prod_settings(monkeypatch)

    assert settings.SERVE_MEDIA_FILES is True


def test_prod_media_serving_can_be_disabled_for_external_proxy(
    monkeypatch,
) -> None:
    settings = load_prod_settings(monkeypatch, DJANGO_SERVE_MEDIA_FILES="False")

    assert settings.SERVE_MEDIA_FILES is False


def teardown_module() -> None:
    sys.modules.pop("pisces_business.settings.prod", None)
    for key in (
        "DJANGO_COOKIE_SECURE",
        "DJANGO_SESSION_COOKIE_SECURE",
        "DJANGO_CSRF_COOKIE_SECURE",
        "DJANGO_SERVE_MEDIA_FILES",
    ):
        os.environ.pop(key, None)
