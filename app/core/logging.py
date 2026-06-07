from __future__ import annotations

import logging
import sys
from typing import Any


LOGGER_NAMES = {
    "gymai": logging.DEBUG,
    "gymai.llm": logging.INFO,
    "gymai.vision": logging.INFO,
    "gymai.weather": logging.INFO,
    "gymai.plan": logging.INFO,
    "gymai.cache": logging.INFO,
    "gymai.encouragement": logging.INFO,
    "uvicorn": logging.WARNING,
    "uvicorn.access": logging.WARNING,
    "sqlalchemy.engine": logging.WARNING,
    "httpx": logging.WARNING,
}


def configure_logging(*, level: int | None = None, json_format: bool = False) -> None:
    """配置统一日志。

    Args:
        level: 全局日志级别，默认 gymai 相关 DEBUG，其余 WARNING
        json_format: True 输出 JSON 格式（生产环境），False 输出纯文本（开发）
    """
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # 清除已有 handler
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    if json_format:
        formatter = _JsonFormatter()
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    handler.setFormatter(formatter)
    root.addHandler(handler)

    # 按模块设置级别
    for name, lvl in LOGGER_NAMES.items():
        logging.getLogger(name).setLevel(level or lvl)

    # 第三方库静默
    for lib in ("openai", "httpcore", "charset_normalizer"):
        logging.getLogger(lib).setLevel(logging.WARNING)


class _JsonFormatter(logging.Formatter):
    """JSON 格式日志（生产环境用）。"""

    def format(self, record: logging.LogRecord) -> str:
        import json

        entry: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            entry["exception"] = self.formatException(record.exc_info)
        if hasattr(record, "extra_data"):
            entry["extra"] = record.extra_data
        return json.dumps(entry, ensure_ascii=False)
