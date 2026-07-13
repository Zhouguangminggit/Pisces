from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Category, DefectLevel, DefectType
from apps.platform_settings.models import (
    PlatformSetting,
    PurchaseNotice,
    RecommendationSlot,
)


class Command(BaseCommand):
    help = "幂等初始化叠鱼交易基础数据"

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        categories = (
            ("digital", "数码"),
            ("appliance", "家电"),
            ("clothing", "服饰"),
            ("books", "图书"),
            ("home", "家居"),
            ("other", "其他"),
        )
        for order, (slug, name) in enumerate(categories, start=1):
            Category.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "sort_order": order, "is_enabled": True},
            )

        levels = (
            ("minor", "轻微瑕疵", "不影响使用", 1),
            ("obvious", "明显瑕疵", "影响美观", 2),
            ("severe", "严重瑕疵", "影响部分功能", 3),
        )
        for code, name, description, order in levels:
            DefectLevel.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "description": description,
                    "sort_order": order,
                    "is_enabled": True,
                },
            )
        for order, name in enumerate(
            ("划痕", "凹陷", "褪色", "功能异常", "缺失配件"), 1
        ):
            DefectType.objects.update_or_create(
                name=name, defaults={"sort_order": order, "is_enabled": True}
            )

        PlatformSetting.objects.get_or_create(pk=1)
        PurchaseNotice.objects.get_or_create(
            version="1.0",
            defaults={
                "title": "残次品购买须知",
                "content": "平台商品均为三手及以上残次品，请确认瑕疵信息后购买。",
                "is_active": True,
            },
        )
        slots = (
            (
                RecommendationSlot.Code.ULTRA_LOW,
                "超低价专区",
                RecommendationSlot.Strategy.LOWEST_PRICE,
                1,
            ),
            (
                RecommendationSlot.Code.NEWEST,
                "新上架",
                RecommendationSlot.Strategy.NEWEST,
                2,
            ),
            (
                RecommendationSlot.Code.FOR_YOU,
                "猜你喜欢",
                RecommendationSlot.Strategy.PERSONALIZED,
                3,
            ),
        )
        for code, title, strategy, sort_order in slots:
            RecommendationSlot.objects.update_or_create(
                code=code,
                defaults={
                    "title": title,
                    "strategy": strategy,
                    "sort_order": sort_order,
                    "is_enabled": True,
                },
            )
        self.stdout.write(self.style.SUCCESS("叠鱼交易基础数据初始化完成。"))
