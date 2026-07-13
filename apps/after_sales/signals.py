from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import RefundEvidence


@receiver(post_delete, sender=RefundEvidence)
def delete_evidence_file(sender, instance: RefundEvidence, **kwargs) -> None:
    if instance.file:
        instance.file.delete(save=False)
