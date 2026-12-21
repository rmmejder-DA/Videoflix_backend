from django.urls import path

from video_app.api.views import HlsFileView, VideoListView

urlpatterns = [
    path('video/', VideoListView.as_view(), name='video_list'),
    path(
        'video/<int:movie_id>/<str:resolution>/index.m3u8',
        HlsFileView.as_view(),
        name='video_manifest',
    ),
    path(
        'video/<int:movie_id>/<str:resolution>/<str:segment>/',
        HlsFileView.as_view(),
        name='video_segment',
    ),
]
