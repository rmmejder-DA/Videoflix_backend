import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import get_user_model
from video_app.models import Video
from video_app.tasks import process_video


class VideoTestCase(TestCase):
    """Creates an authenticated client and a temporary private media root."""

    def setUp(self):
        self.client = APIClient()
        user = get_user_model().objects.create_user(username='a@example.com', email='a@example.com', password='x')
        self.client.cookies['access_token'] = str(RefreshToken.for_user(user).access_token)
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        self.override = override_settings(PRIVATE_MEDIA_ROOT=Path(self.media_dir.name))
        self.override.enable()
        self.addCleanup(self.override.disable)
        cache.clear()

    def create_video(self, title, **extra):
        return Video.objects.create(title=title, video_file=f'originals/{title}.mp4', **extra)


class VideoListTests(VideoTestCase):
    """Tests for the cached video list."""

    def test_list_is_ordered_newest_first_with_null_thumbnail(self):
        self.create_video('old')
        self.create_video('new')
        response = self.client.get(reverse('video_list'))
        self.assertEqual([item['title'] for item in response.data], ['new', 'old'])
        self.assertIsNone(response.data[0]['thumbnail_url'])

    def test_list_is_invalidated_when_video_changes(self):
        self.create_video('first')
        self.client.get(reverse('video_list'))
        self.create_video('second')
        self.assertEqual(len(self.client.get(reverse('video_list')).data), 2)


class HlsStreamingTests(VideoTestCase):
    """Tests for manifest and segment delivery."""

    def write_rendition(self, video_id, resolution, name, content):
        folder = Path(self.media_dir.name) / 'hls' / str(video_id) / resolution
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)

    def test_manifest_is_served_with_hls_content_type(self):
        self.write_rendition(1, '720p', 'index.m3u8', b'#EXTM3U')
        response = self.client.get('/api/video/1/720p/index.m3u8')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/vnd.apple.mpegurl')

    def test_segment_is_served_as_mpeg_transport_stream(self):
        self.write_rendition(1, '480p', '000.ts', b'ts-data')
        response = self.client.get('/api/video/1/480p/000.ts/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'video/MP2T')

    def test_unknown_resolution_returns_404(self):
        self.write_rendition(1, '720p', 'index.m3u8', b'#EXTM3U')
        self.assertEqual(self.client.get('/api/video/1/4k/index.m3u8').status_code, 404)

    def test_non_ts_segment_name_returns_404(self):
        self.write_rendition(1, '480p', 'secret.txt', b'data')
        self.assertEqual(self.client.get('/api/video/1/480p/secret.txt/').status_code, 404)


class VideoProcessingTests(VideoTestCase):
    """Tests for queuing and the conversion job."""

    def test_new_video_queues_conversion_after_commit(self):
        with patch('video_app.signals.enqueue') as enqueue, self.captureOnCommitCallbacks(execute=True):
            video = self.create_video('queued')
        enqueue.assert_called_once_with(process_video, video.pk)

    def test_deleting_video_invalidates_cached_list(self):
        video = self.create_video('gone')
        self.client.get(reverse('video_list'))
        video.delete()
        self.assertEqual(self.client.get(reverse('video_list')).data, [])

    def test_process_video_creates_all_renditions_and_thumbnail(self):
        video = self.create_video('convert')
        with override_settings(MEDIA_ROOT=Path(self.media_dir.name)), \
                patch('video_app.tasks.run_ffmpeg') as run_ffmpeg:
            process_video(video.pk)
        self.assertEqual(run_ffmpeg.call_count, 4)
        video.refresh_from_db()
        self.assertTrue(video.thumbnail.name)
