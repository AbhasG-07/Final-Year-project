"""FabricSpec FastAPI application."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .config import REPO_DIR, Settings, get_settings
from .services.providers import build_provider
from .services.store import Store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(name)s :: %(message)s",
)
logger = logging.getLogger("fabricspec")


def create_app(
    settings: Settings | None = None,
    provider_factory: Callable[[Settings], object] | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    factory = provider_factory or build_provider

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.ensure_directories()
        app.state.settings = settings
        app.state.store = Store(settings.db_path)
        app.state.provider_factory = factory
        logger.info(
            "FabricSpec %s started · provider=%s model=%s configured=%s fixture=%s",
            settings.app_version,
            settings.provider,
            settings.model,
            settings.provider_configured,
            settings.fixture_mode_active,
        )
        yield

    app = FastAPI(
        title="FabricSpec API",
        version=settings.app_version,
        description=(
            "Multimodal textile classification and deterministic manufacturing specification. "
            "Fibre identification is out of scope."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.include_router(router)

    frontend_dist = REPO_DIR / "frontend" / "dist"
    if frontend_dist.exists():
        assets = frontend_dist / "assets"
        if assets.exists():
            app.mount("/assets", StaticFiles(directory=assets), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa(full_path: str, request: Request):
            if full_path.startswith("api/"):
                return JSONResponse({"detail": "Not found"}, status_code=404)
            candidate = frontend_dist / full_path
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            index = frontend_dist / "index.html"
            if index.exists():
                return FileResponse(index)
            return JSONResponse({"detail": "Frontend build not found."}, status_code=404)

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "message": "Frontend is not built. Run the Vite dev server or build frontend/dist.",
        }

    return app


app = create_app()
