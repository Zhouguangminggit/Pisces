import importlib
import sys

import pytest
from django.test import override_settings
from django.urls import Resolver404, clear_url_caches, resolve
from django.views.static import serve


def reload_project_urls():
    clear_url_caches()
    module = importlib.import_module("pisces_business.urls")
    return importlib.reload(module)


def test_media_urls_are_registered_when_media_serving_is_enabled(tmp_path) -> None:
    with override_settings(
        DEBUG=False,
        SERVE_MEDIA_FILES=True,
        MEDIA_URL="/media/",
        MEDIA_ROOT=tmp_path,
    ):
        urls = reload_project_urls()

        match = resolve("/media/example.png", urlconf=urls)

        assert match.func == serve
        assert match.kwargs["document_root"] == tmp_path


def test_media_urls_are_not_registered_when_media_serving_is_disabled(
    tmp_path,
) -> None:
    with override_settings(
        DEBUG=False,
        SERVE_MEDIA_FILES=False,
        MEDIA_URL="/media/",
        MEDIA_ROOT=tmp_path,
    ):
        urls = reload_project_urls()

        with pytest.raises(Resolver404):
            resolve("/media/example.png", urlconf=urls)


def teardown_module() -> None:
    sys.modules.pop("pisces_business.urls", None)
    clear_url_caches()
