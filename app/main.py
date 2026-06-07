from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import GymAIError
from app.core.logging import configure_logging

# 应用启动时配置日志（开发环境用文本格式）
configure_logging()
logger = logging.getLogger("gymai")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI 健身陪伴系统 — 今日训练建议生成",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── 健康检查 ──
    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    # ── 全局异常处理 ──
    @app.exception_handler(GymAIError)
    async def gymai_error_handler(request: Request, exc: GymAIError) -> JSONResponse:
        logger.warning(
            "业务异常 path=%s code=%s status=%s message=%s",
            request.url.path,
            exc.code,
            exc.status_code,
            exc.message,
        )
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "未处理的异常 path=%s error=%s",
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "服务器内部错误，请稍后再试。",
                }
            },
        )

    # ── 注册 API 路由（优先级高） ──
    app.include_router(api_router, prefix="/api/v1")

    # ── 静态文件（前端 UI） ──
    static_dir = Path(__file__).resolve().parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

        # 首页入口
        index_html = static_dir / "index.html"
        if index_html.exists():
            content = index_html.read_text(encoding="utf-8")

            @app.get("/", include_in_schema=False)
            async def serve_index():
                from fastapi.responses import HTMLResponse
                return HTMLResponse(content)

    return app


app = create_app()
