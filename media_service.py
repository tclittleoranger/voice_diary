"""媒体文件服务：类型识别、导入、缩略图、时长和系统打开。"""

import mimetypes
import os
import shutil
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

import av
from PIL import Image, ImageOps

import db

KIND_AUDIO = "audio"
KIND_IMAGE = "image"
KIND_VIDEO = "video"

AUDIO_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".aac",
    ".flac",
    ".ogg",
    ".wma",
}
IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".gif",
    ".webp",
    ".tif",
    ".tiff",
}
VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".webm",
    ".wmv",
    ".m4v",
    ".mpg",
    ".mpeg",
    ".3gp",
}

AUDIO_PATTERNS = " ".join(f"*{suffix}" for suffix in sorted(AUDIO_EXTENSIONS))
IMAGE_PATTERNS = " ".join(f"*{suffix}" for suffix in sorted(IMAGE_EXTENSIONS))
VIDEO_PATTERNS = " ".join(f"*{suffix}" for suffix in sorted(VIDEO_EXTENSIONS))
MEDIA_PATTERNS = " ".join(
    (AUDIO_PATTERNS, IMAGE_PATTERNS, VIDEO_PATTERNS)
)


def detect_kind(path: str | Path) -> str | None:
    suffix = Path(path).suffix.lower()
    if suffix in AUDIO_EXTENSIONS:
        return KIND_AUDIO
    if suffix in IMAGE_EXTENSIONS:
        return KIND_IMAGE
    if suffix in VIDEO_EXTENSIONS:
        return KIND_VIDEO
    return None


def copy_media_to_data(source: Path, date_text: str, kind: str) -> str:
    """复制媒体文件到对应目录，返回相对于 data 目录的路径。"""
    if kind not in db.MEDIA_DIRS:
        raise ValueError("不支持的媒体类型")
    folder = db.MEDIA_DIRS[kind]
    folder.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%H%M%S")
    base_name = f"{date_text}_{timestamp}_{source.stem}"
    counter = 0
    while True:
        extra = f"_{counter}" if counter else ""
        target = folder / f"{base_name}{extra}{source.suffix}"
        if not target.exists():
            break
        counter += 1

    try:
        shutil.copy2(source, target)
    except OSError:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return target.relative_to(db.DATA_DIR).as_posix()


def store_media(source: Path, date_text: str, kind: str) -> dict:
    """复制一个媒体文件并返回写入数据库所需的信息。"""
    relative = copy_media_to_data(source, date_text, kind)
    target = db.DATA_DIR / relative
    return {
        "kind": kind,
        "path": relative,
        "original_name": source.name,
        "mime": mimetypes.guess_type(source.name)[0] or "",
        "size": target.stat().st_size,
    }


def make_thumbnail(
    path: str | Path,
    kind: str,
    max_size: tuple[int, int] = (180, 120),
) -> Image.Image | None:
    """生成图片或视频的首帧缩略图；失败时返回 None。"""
    try:
        if kind == KIND_IMAGE:
            with Image.open(path) as original:
                image = ImageOps.exif_transpose(original)
                if image.mode not in ("RGB", "RGBA"):
                    image = image.convert("RGBA")
                else:
                    image = image.copy()
                image.thumbnail(max_size, Image.Resampling.LANCZOS)
                return image
        if kind == KIND_VIDEO:
            with av.open(str(path)) as container:
                stream = next(
                    (item for item in container.streams if item.type == "video"),
                    None,
                )
                if stream is None:
                    return None
                for frame in container.decode(stream):
                    image = frame.to_image()
                    image.thumbnail(max_size, Image.Resampling.LANCZOS)
                    return image
    except Exception:
        return None
    return None


def video_duration(path: str | Path) -> float:
    """读取视频时长（秒）；无法读取时返回 0。"""
    try:
        with av.open(str(path)) as container:
            stream = next(
                (item for item in container.streams if item.type == "video"),
                None,
            )
            if stream is None:
                return 0.0
            if stream.duration is not None and stream.time_base is not None:
                return max(0.0, float(stream.duration * stream.time_base))
            if container.duration is not None:
                return max(0.0, float(container.duration / av.time_base))
    except Exception:
        pass
    return 0.0


def open_with_system(path: str | Path) -> None:
    """使用系统默认程序打开媒体文件。"""
    path = Path(path)
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        webbrowser.open(path.as_uri())
