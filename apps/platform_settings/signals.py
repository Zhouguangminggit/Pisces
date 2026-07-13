from functools import partial

from django.db import transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from .models import Banner


@receiver(post_delete, sender=Banner)
def delete_banner_file(sender, instance: Banner, **kwargs) -> None:
    if instance.image:
        instance.image.delete(save=False)


@receiver(pre_save, sender=Banner)
def delete_replaced_banner_file(sender, instance: Banner, **kwargs) -> None:
    if not instance.pk:
        return
    previous = Banner.objects.filter(pk=instance.pk).first()
    if previous and previous.image and previous.image.name != instance.image.name:
        transaction.on_commit(
            partial(previous.image.storage.delete, previous.image.name)
        )
