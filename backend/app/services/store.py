"""SQLite persistence for analyses and image metadata.

Small, dependency-free, and deliberately simple: a single-user demonstration
does not need an ORM. Every write is serialised through a process-wide lock and
stored in WAL mode.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models.schemas import (
    AnalysisMetadata,
    AnalysisRecord,
    AnalysisStatus,
    AnalysisSummary,
    ImageAsset,
    ImageKind,
    PipelineStages,
    StageState,
    StageStatus,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL,
    title TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    stages_json TEXT NOT NULL,
    classification_json TEXT,
    rules_json TEXT,
    report_json TEXT,
    error TEXT,
    failed_stage TEXT,
    is_fixture INTEGER NOT NULL DEFAULT 0,
    model_id TEXT,
    provider TEXT
);

CREATE TABLE IF NOT EXISTS images (
    id TEXT PRIMARY KEY,
    analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    source_url TEXT,
    attribution TEXT,
    position INTEGER NOT NULL DEFAULT 0,
    stored_path TEXT NOT NULL,
    thumb_path TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_images_analysis ON images(analysis_id, position);
CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at DESC);
"""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


class Store:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    # ------------------------------------------------------------------ create
    def create(
        self,
        *,
        analysis_id: str,
        title: str,
        metadata: AnalysisMetadata,
        is_fixture: bool = False,
    ) -> AnalysisRecord:
        now = utcnow()
        stages = PipelineStages()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analyses
                (id, created_at, updated_at, status, title, metadata_json,
                 stages_json, is_fixture)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    _iso(now),
                    _iso(now),
                    AnalysisStatus.DRAFT.value,
                    title,
                    metadata.model_dump_json(),
                    stages.model_dump_json(),
                    int(is_fixture),
                ),
            )
        record = self.get(analysis_id)
        assert record is not None
        return record

    def add_images(self, analysis_id: str, images: list[tuple[ImageAsset, Path, Path]]) -> None:
        with self._lock, self._connect() as conn:
            for asset, stored, thumb in images:
                conn.execute(
                    """
                    INSERT INTO images
                    (id, analysis_id, kind, filename, content_type, size_bytes,
                     width, height, sha256, source_url, attribution, position,
                     stored_path, thumb_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset.id,
                        analysis_id,
                        asset.kind.value,
                        asset.filename,
                        asset.content_type,
                        asset.size_bytes,
                        asset.width,
                        asset.height,
                        asset.sha256,
                        asset.source_url,
                        asset.attribution,
                        asset.position,
                        str(stored),
                        str(thumb),
                    ),
                )
            self._touch(conn, analysis_id)

    # -------------------------------------------------------------------- read
    def get(self, analysis_id: str) -> AnalysisRecord | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if row is None:
                return None
            image_rows = conn.execute(
                "SELECT * FROM images WHERE analysis_id = ? ORDER BY position, id",
                (analysis_id,),
            ).fetchall()
        return self._to_record(row, image_rows)

    def list(self, limit: int = 50, offset: int = 0) -> list[AnalysisSummary]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT a.*, (SELECT COUNT(*) FROM images i WHERE i.analysis_id = a.id) AS image_count
                FROM analyses a ORDER BY a.created_at DESC LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            thumbs: dict[str, str] = {}
            for row in rows:
                thumb = conn.execute(
                    """
                    SELECT id FROM images WHERE analysis_id = ?
                    ORDER BY CASE kind WHEN 'full_garment' THEN 0 WHEN 'macro_fabric' THEN 1 ELSE 2 END,
                             position LIMIT 1
                    """,
                    (row["id"],),
                ).fetchone()
                if thumb:
                    thumbs[row["id"]] = thumb["id"]
        return [self._to_summary(row, thumbs.get(row["id"])) for row in rows]

    def stats(self) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
            complete = conn.execute(
                "SELECT COUNT(*) FROM analyses WHERE status = ?", (AnalysisStatus.COMPLETE.value,)
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM analyses WHERE status = ?", (AnalysisStatus.FAILED.value,)
            ).fetchone()[0]
            images = conn.execute("SELECT COUNT(*) FROM images").fetchone()[0]
        return {"total": total, "complete": complete, "failed": failed, "images": images}

    # ------------------------------------------------------------------- write
    def update(
        self,
        analysis_id: str,
        *,
        status: AnalysisStatus | None = None,
        classification: Any = None,
        rules: Any = None,
        report: Any = None,
        error: str | None = None,
        failed_stage: str | None = None,
        clear_error: bool = False,
        model_id: str | None = None,
        provider: str | None = None,
    ) -> None:
        updates: list[str] = []
        values: list[Any] = []
        if status is not None:
            updates.append("status = ?")
            values.append(status.value)
        if classification is not None:
            updates.append("classification_json = ?")
            values.append(classification.model_dump_json())
        if rules is not None:
            updates.append("rules_json = ?")
            values.append(json.dumps(rules, default=str))
        if report is not None:
            updates.append("report_json = ?")
            values.append(json.dumps(report, default=str))
        if error is not None:
            updates.append("error = ?")
            values.append(error)
        if failed_stage is not None:
            updates.append("failed_stage = ?")
            values.append(failed_stage)
        if clear_error:
            updates.append("error = NULL")
            updates.append("failed_stage = NULL")
        if model_id is not None:
            updates.append("model_id = ?")
            values.append(model_id)
        if provider is not None:
            updates.append("provider = ?")
            values.append(provider)
        if not updates:
            return
        updates.append("updated_at = ?")
        values.append(_iso(utcnow()))
        values.append(analysis_id)
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE analyses SET {', '.join(updates)} WHERE id = ?", values)

    def set_stage(
        self,
        analysis_id: str,
        stage: str,
        status: StageStatus,
        *,
        error: str | None = None,
        message: str | None = None,
    ) -> PipelineStages:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT stages_json FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if row is None:
                raise KeyError(analysis_id)
            stages = PipelineStages.model_validate_json(row["stages_json"])
            state: StageState = getattr(stages, stage)
            now = utcnow()
            if status is StageStatus.RUNNING:
                state.started_at = now
                state.completed_at = None
                state.duration_ms = None
                state.error = None
            elif status in (StageStatus.COMPLETE, StageStatus.FAILED, StageStatus.SKIPPED):
                state.completed_at = now
                if state.started_at:
                    state.duration_ms = int((now - state.started_at).total_seconds() * 1000)
            state.status = status
            if error is not None:
                state.error = error
            if message is not None:
                state.message = message
            conn.execute(
                "UPDATE analyses SET stages_json = ?, updated_at = ? WHERE id = ?",
                (stages.model_dump_json(), _iso(now), analysis_id),
            )
        return stages

    def reset_stages(self, analysis_id: str) -> None:
        stages = PipelineStages()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE analyses SET stages_json = ?, status = ?, classification_json = NULL, "
                "rules_json = NULL, report_json = NULL, error = NULL, failed_stage = NULL, "
                "updated_at = ? WHERE id = ?",
                (
                    stages.model_dump_json(),
                    AnalysisStatus.DRAFT.value,
                    _iso(utcnow()),
                    analysis_id,
                ),
            )

    def delete(self, analysis_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            return cur.rowcount > 0

    def image_paths(self, analysis_id: str) -> list[tuple[ImageAsset, str, str]]:
        record = self.get(analysis_id)
        if not record:
            return []
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM images WHERE analysis_id = ? ORDER BY position, id",
                (analysis_id,),
            ).fetchall()
        assets = {a.id: a for a in record.images}
        return [
            (assets[row["id"]], row["stored_path"], row["thumb_path"])
            for row in rows
            if row["id"] in assets
        ]

    # ------------------------------------------------------------------ helpers
    def _touch(self, conn: sqlite3.Connection, analysis_id: str) -> None:
        conn.execute(
            "UPDATE analyses SET updated_at = ? WHERE id = ?",
            (_iso(utcnow()), analysis_id),
        )

    def _to_record(self, row: sqlite3.Row, image_rows: list[sqlite3.Row]) -> AnalysisRecord:
        images = [
            ImageAsset(
                id=r["id"],
                kind=ImageKind(r["kind"]),
                filename=r["filename"],
                content_type=r["content_type"],
                size_bytes=r["size_bytes"],
                width=r["width"],
                height=r["height"],
                sha256=r["sha256"],
                source_url=r["source_url"],
                attribution=r["attribution"],
                position=r["position"],
            )
            for r in image_rows
        ]
        classification = None
        if row["classification_json"]:
            from ..models.schemas import ClassificationResult

            classification = ClassificationResult.model_validate_json(row["classification_json"])
        return AnalysisRecord(
            id=row["id"],
            created_at=_parse(row["created_at"]) or utcnow(),
            updated_at=_parse(row["updated_at"]) or utcnow(),
            status=AnalysisStatus(row["status"]),
            title=row["title"],
            metadata=AnalysisMetadata.model_validate_json(row["metadata_json"]),
            images=images,
            stages=PipelineStages.model_validate_json(row["stages_json"]),
            classification=classification,
            rules=json.loads(row["rules_json"]) if row["rules_json"] else None,
            report=json.loads(row["report_json"]) if row["report_json"] else None,
            error=row["error"],
            failed_stage=row["failed_stage"],
            is_fixture=bool(row["is_fixture"]),
            model_id=row["model_id"],
            provider=row["provider"],
        )

    def _to_summary(self, row: sqlite3.Row, thumb_id: str | None) -> AnalysisSummary:
        classification = None
        review_flags = 0
        if row["classification_json"]:
            from ..models.schemas import ClassificationResult

            classification = ClassificationResult.model_validate_json(row["classification_json"])
            review_flags = len(classification.review_flags)
            for prop in (
                classification.structure,
                classification.weave,
                classification.knit,
                classification.weight,
            ):
                review_flags += int(prop.human_review_required)
            review_flags += sum(int(i.human_review_required) for i in classification.surface_finishes)
            review_flags += sum(int(i.human_review_required) for i in classification.stitches)
        metadata = AnalysisMetadata.model_validate_json(row["metadata_json"])
        return AnalysisSummary(
            id=row["id"],
            created_at=_parse(row["created_at"]) or utcnow(),
            updated_at=_parse(row["updated_at"]) or utcnow(),
            status=AnalysisStatus(row["status"]),
            title=row["title"],
            structure=classification.structure.value if classification else None,
            weave=classification.weave.value if classification else None,
            weight=classification.weight.value if classification else None,
            garment_category=metadata.garment_category,
            image_count=row["image_count"],
            review_flags=review_flags,
            is_fixture=bool(row["is_fixture"]),
            model_id=row["model_id"],
            thumbnail_url=f"/api/analyses/{row['id']}/images/{thumb_id}/thumbnail" if thumb_id else None,
        )
