from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Message


@receiver(post_delete, sender=Message)
def delete_message_image(sender, instance: Message, **kwargs) -> None:
    if instance.image:
        instance.image.delete(save=False)
