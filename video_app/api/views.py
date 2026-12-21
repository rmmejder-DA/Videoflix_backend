from django.core.cache import cache
from django.http import FileResponse, Http404
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from video_app.api.serializers import VideoSerializer
from video_app.models import Video
from video_app.utils import (
    MANIFEST_NAME,
    VIDEO_LIST_CACHE_KEY,
    VIDEO_LIST_CACHE_TIMEOUT,
    get_hls_file_path,
)

HLS_CONTENT_TYPES = {
    MANIFEST_NAME: 'application/vnd.apple.mpegurl',
}
SEGMENT_CONTENT_TYPE = 'video/MP2T'


class VideoListView(ListAPIView):
    """Lists all videos, newest first, from the Redis cache when available."""

    queryset = Video.objects.all()
    serializer_class = VideoSerializer

    def list(self, request, *args, **kwargs):
        data = cache.get(VIDEO_LIST_CACHE_KEY)
        if data is None:
            serializer = self.get_serializer(self.get_queryset(), many=True)
            data = [dict(item) for item in serializer.data]
            cache.set(VIDEO_LIST_CACHE_KEY, data, VIDEO_LIST_CACHE_TIMEOUT)
        return Response(data)


class HlsFileView(APIView):
    """Streams the HLS manifest or a single TS segment of a video rendition."""

    queryset = Video.objects.all()

    def get(self, request, movie_id, resolution, segment=MANIFEST_NAME):
        path = get_hls_file_path(movie_id, resolution, segment)
        if path is None:
            raise Http404('File not found.')
        content_type = HLS_CONTENT_TYPES.get(segment, SEGMENT_CONTENT_TYPE)
        return FileResponse(open(path, 'rb'), content_type=content_type)
