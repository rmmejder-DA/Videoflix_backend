from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django_rq import enqueue

from video_app.models import Video
from video_app.tasks import process_video
from video_app.utils import invalidate_video_cache


@receiver(post_save, sender=Video)
def video_saved(sender, instance, created, **kwargs):
    """Clear the list cache and queue conversion for newly uploaded videos."""
    invalidate_video_cache()
    if created:
        transaction.on_commit(lambda: enqueue(process_video, instance.pk))


@receiver(post_delete, sender=Video)
def video_deleted(sender, instance, **kwargs):
    """Clear the list cache when a video is removed."""
    invalidate_video_cache()
