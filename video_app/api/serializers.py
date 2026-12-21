from rest_framework import serializers

from video_app.models import Video


class VideoSerializer(serializers.ModelSerializer):
    """Video metadata with an absolute thumbnail URL."""

    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = ['id', 'created_at', 'title', 'description', 'thumbnail_url', 'category']

    def get_thumbnail_url(self, obj):
        """Return the absolute URL of the thumbnail or None if it is not ready."""
        if not obj.thumbnail:
            return None
        return self.context['request'].build_absolute_uri(obj.thumbnail.url)
