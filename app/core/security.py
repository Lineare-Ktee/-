from __future__ import annotations

import re
from uuid import UUID

# URL 安全校验：只允许 http / https
SAFE_URL_PATTERN = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)

# 危险文件扩展名
BLOCKED_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".vbs", ".dll", ".scr"}

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}


def is_safe_url(url: str) -> bool:
    """校验 URL 是否安全（仅允许 http/https）。"""
    return bool(SAFE_URL_PATTERN.match(url))


def is_allowed_image_url(url: str) -> bool:
    """校验是否为允许的图片 URL。"""
    if not is_safe_url(url):
        return False
    ext = _extract_extension(url)
    return ext in ALLOWED_IMAGE_EXTENSIONS


def is_allowed_video_url(url: str) -> bool:
    """校验是否为允许的视频 URL。"""
    if not is_safe_url(url):
        return False
    ext = _extract_extension(url)
    return ext in ALLOWED_VIDEO_EXTENSIONS


def _extract_extension(url: str) -> str:
    """从 URL 中提取文件扩展名（小写）。"""
    path = url.split("?")[0].split("#")[0]
    _, dot_ext = path.lower().rsplit(".", 1) if "." in path else ("", "")
    return f".{dot_ext}" if dot_ext else ""


def validate_user_id(user_id: str) -> bool:
    """校验 user_id 是否为合法 UUID。"""
    try:
        UUID(user_id)
        return True
    except (ValueError, AttributeError):
        return False


def sanitize_nickname(nickname: str, max_length: int = 64) -> str:
    """清理昵称：去除首尾空格，截断，过滤不可见字符。"""
    cleaned = "".join(c for c in nickname if c.isprintable()).strip()
    return cleaned[:max_length]
