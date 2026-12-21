"""Helpers for private HLS paths, ffmpeg commands and the video list cache."""
import re
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.files.storage import FileSystemStorage

RESOLUTIONS = {'480p': 480, '720p': 720, '1080p': 1080}
VIDEO_LIST_CACHE_KEY = 'video_list'
VIDEO_LIST_CACHE_TIMEOUT = 60 * 15
MANIFEST_NAME = 'index.m3u8'
SEGMENT_PATTERN = re.compile(r'^[\w.-]+\.ts$')


def private_storage():
    """Return the storage for original videos, outside MEDIA_ROOT."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def hls_directory(video_id, resolution):
    """Return the private directory holding the HLS files of one rendition."""
    return Path(settings.PRIVATE_MEDIA_ROOT) / 'hls' / str(video_id) / resolution


def thumbnail_directory():
    """Return the public directory for thumbnails."""
    return Path(settings.MEDIA_ROOT) / 'thumbnails'


def get_hls_file_path(video_id, resolution, filename):
    """Return the path of a manifest or segment, or None if it is not allowed or missing."""
    if resolution not in RESOLUTIONS:
        return None
    if filename != MANIFEST_NAME and not SEGMENT_PATTERN.match(filename):
        return None
    path = hls_directory(video_id, resolution) / filename
    return path if path.is_file() else None


def build_hls_command(source, output_dir, height):
    """Return the ffmpeg arguments that create a VOD HLS rendition."""
    return [
        'ffmpeg', '-y', '-i', str(source),
        '-vf', f'scale=-2:{height}',
        '-c:v', 'libx264', '-crf', '23', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '128k',
        '-hls_time', '10', '-hls_playlist_type', 'vod',
        '-hls_segment_filename', str(output_dir / '%03d.ts'),
        str(output_dir / MANIFEST_NAME),
    ]


def build_thumbnail_command(source, target):
    """Return the ffmpeg arguments that extract one frame as JPEG."""
    return ['ffmpeg', '-y', '-i', str(source), '-ss', '00:00:01', '-vframes', '1', str(target)]


def run_ffmpeg(command):
    """Run ffmpeg and raise CalledProcessError if it fails."""
    subprocess.run(command, check=True, capture_output=True)


def invalidate_video_cache():
    """Remove the cached video list so the next request rebuilds it."""
    cache.delete(VIDEO_LIST_CACHE_KEY)
