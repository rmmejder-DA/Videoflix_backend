"""Background jobs that convert uploaded videos with ffmpeg."""
from video_app.models import Video
from video_app.utils import (
    RESOLUTIONS,
    build_hls_command,
    build_thumbnail_command,
    hls_directory,
    invalidate_video_cache,
    run_ffmpeg,
    thumbnail_directory,
)


def process_video(video_id):
    """Create all HLS renditions and the thumbnail of a video."""
    video = Video.objects.get(pk=video_id)
    source = video.video_file.path
    for resolution, height in RESOLUTIONS.items():
        convert_rendition(source, video.pk, resolution, height)
    thumbnail = create_thumbnail(source, video.pk)
    Video.objects.filter(pk=video.pk).update(thumbnail=thumbnail)
    invalidate_video_cache()


def convert_rendition(source, video_id, resolution, height):
    """Create the HLS playlist and segments for one resolution."""
    output_dir = hls_directory(video_id, resolution)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(build_hls_command(source, output_dir, height))


def create_thumbnail(source, video_id):
    """Extract a frame as thumbnail and return its storage name."""
    directory = thumbnail_directory()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f'{video_id}.jpg'
    run_ffmpeg(build_thumbnail_command(source, target))
    return f'thumbnails/{target.name}'
