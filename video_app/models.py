from django.db import models
from video_app.utils import private_storage


class Video(models.Model):
    """A video with metadata; the original file is kept in private storage."""

    created_at = models.DateTimeField(auto_now_add=True)
    title = models.CharField(max_length=80)
    description = models.TextField(max_length=500, blank=True)
    category = models.CharField(max_length=50, blank=True)
    video_file = models.FileField(upload_to='originals', storage=private_storage)
    thumbnail = models.FileField(upload_to='thumbnails', blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
