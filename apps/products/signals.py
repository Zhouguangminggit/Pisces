from functools import partial

from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.db.models.signals import post_delete, pre_delete, pre_save
from django.dispatch import receiver

from apps.catalog.models import AttributeTag, DefectType

from .models import ProductImage


@receiver(post_delete, sender=ProductImage)
def delete_product_image_file(sender, instance: ProductImage, **kwargs) -> None:
    if instance.image:
        instance.image.delete(save=False)


@receiver(pre_save, sender=ProductImage)
def delete_replaced_product_image(sender, instance: ProductImage, **kwargs) -> None:
    if not instance.pk:
        return
    previous = ProductImage.objects.filter(pk=instance.pk).first()
    if previous and previous.image and previous.image.name != instance.image.name:
        transaction.on_commit(
            partial(previous.image.storage.delete, previous.image.name)
        )


@receiver(pre_delete, sender=DefectType)
@receiver(pre_delete, sender=AttributeTag)
def protect_used_product_tag(sender, instance, **kwargs) -> None:
    if instance.products.exists():
        raise ProtectedError("已被商品使用的标签不能删除，请改为停用。", {instance})
