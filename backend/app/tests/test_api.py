from __future__ import annotations

import io
import json

from fastapi.testclient import TestClient
from PIL import Image

from app.config import Settings
from app.main import create_app
from app.rules import rule_registry
from app.services.providers.base import ProviderError, VisionResponse
from app.tests.conftest import StubVisionProvider, image_bytes


def create_payload(**metadata):
    base = {"garment_category": "shirt", "fabric_gsm": 210, "fabric_width_cm": 150}
    base.update(metadata)
    return json.dumps(base)


def upload_files():
    return [
        ("full_garment", ("full.jpg", image_bytes((200, 190, 180)), "image/jpeg")),
        ("macro_fabric", ("macro.jpg", image_bytes((150, 140, 170)), "image/jpeg")),
        ("seam_detail", ("seam.jpg", image_bytes((90, 90, 100)), "image/jpeg")),
    ]


def test_health_and_config(client: TestClient):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    config = client.get("/api/config")
    assert config.status_code == 200
    body = config.json()
    assert body["fibreIdentification"] == "deferred"
    assert body["fineTuning"] is False
    assert "plain" in body["taxonomy"]["weave"]
    assert body["provider"] == "fixture"


def test_provider_status_is_honest(client: TestClient):
    response = client.get("/api/provider/status")
    assert response.status_code == 200
    body = response.json()
    assert body["fixture_mode"] is True
    assert "demonstration" in body["message"].lower()


def test_full_pipeline_and_downloads(client: TestClient):
    response = client.post(
        "/api/analyses",
        data={"metadata": create_payload(), "auto_run": "true"},
        files=upload_files(),
    )
    assert response.status_code == 201, response.text
    analysis_id = response.json()["id"]

    status = client.get(f"/api/analyses/{analysis_id}/status").json()
    assert status["status"] == "complete", status
    assert status["progress"] == 100
    assert status["stages"]["classification"]["status"] == "complete"
    assert status["stages"]["rules"]["status"] == "complete"
    assert status["stages"]["report"]["status"] == "complete"

    record = client.get(f"/api/analyses/{analysis_id}").json()
    assert record["classification"]["structure"]["value"] == "woven"
    assert record["classification"]["weight"]["status"] == "measured"
    assert record["rules"]["primary_machine"] is not None
    assert record["report"]["sections"]
    assert len(record["report"]["sections"]) == 15

    report = client.get(f"/api/analyses/{analysis_id}/report")
    assert report.status_code == 200
    report_body = report.json()
    assert report_body["report"]["status"] == "draft_for_expert_review"
    assert report_body["report"]["rule_ids"]

    pdf = client.get(f"/api/analyses/{analysis_id}/report.pdf")
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"
    assert len(pdf.content) > 10_000

    export = client.get(f"/api/analyses/{analysis_id}/report.json")
    assert export.status_code == 200
    exported = export.json()
    assert exported["analysis"]["id"] == analysis_id
    assert exported["classification"]["structure"]["value"] == "woven"
    assert "rule_engine" in exported

    history = client.get("/api/analyses").json()
    assert any(item["id"] == analysis_id for item in history)

    image_url = record["images"][1]["id"]
    image_response = client.get(f"/api/analyses/{analysis_id}/images/{image_url}")
    assert image_response.status_code == 200
    assert image_response.headers["content-type"].startswith("image/jpeg")
    thumb = client.get(f"/api/analyses/{analysis_id}/images/{image_url}?thumbnail=true")
    assert thumb.status_code == 200

    deleted = client.delete(f"/api/analyses/{analysis_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/analyses/{analysis_id}").status_code == 404


def test_incomplete_image_set_is_supported(client: TestClient):
    response = client.post(
        "/api/analyses",
        data={"metadata": create_payload(), "auto_run": "true"},
        files=[("full_garment", ("full.jpg", image_bytes(), "image/jpeg"))],
    )
    assert response.status_code == 201
    analysis_id = response.json()["id"]
    record = client.get(f"/api/analyses/{analysis_id}").json()
    assert record["status"] == "complete"
    # The stub model claims a weave, but validation must refuse it without a macro image.
    assert record["classification"]["weave"]["value"] == "unknown"
    assert record["classification"]["stitches"] == []
    assert any("macro" in flag.lower() for flag in record["classification"]["review_flags"])


def test_rejects_non_image_upload(client: TestClient):
    response = client.post(
        "/api/analyses",
        data={"metadata": "{}", "auto_run": "true"},
        files=[("macro_fabric", ("bad.jpg", b"this is not an image", "image/jpeg"))],
    )
    assert response.status_code == 400
    assert "not a readable image" in response.json()["detail"].lower()
    assert client.get("/api/analyses").json() == []


def test_rejects_unsupported_content_type(client: TestClient):
    response = client.post(
        "/api/analyses",
        data={"metadata": "{}", "auto_run": "true"},
        files=[("macro_fabric", ("fabric.gif", image_bytes(), "image/gif"))],
    )
    assert response.status_code == 400


def test_rejects_too_many_images(client: TestClient):
    files = [("macro_fabric", (f"m{i}.jpg", image_bytes(), "image/jpeg")) for i in range(7)]
    response = client.post(
        "/api/analyses",
        data={"metadata": "{}", "auto_run": "true"},
        files=files,
    )
    assert response.status_code == 400
    assert "At most 6" in response.json()["detail"]


class FailingProvider(StubVisionProvider):
    async def complete_json(self, request):
        raise ProviderError("Simulated provider outage", retryable=False, code="outage")


def test_provider_failure_is_persisted(test_settings: Settings):
    app = create_app(test_settings, provider_factory=lambda _settings: FailingProvider())
    with TestClient(app) as client:
        response = client.post(
            "/api/analyses",
            data={"metadata": create_payload(), "auto_run": "true"},
            files=upload_files(),
        )
        assert response.status_code == 201
        analysis_id = response.json()["id"]
        status = client.get(f"/api/analyses/{analysis_id}/status").json()
        assert status["status"] == "failed"
        assert status["failed_stage"] == "classification"
        assert "Simulated provider outage" in status["error"]
        retry = client.post(f"/api/analyses/{analysis_id}/retry")
        assert retry.status_code == 202


def test_rules_catalog(client: TestClient):
    response = client.get("/api/rules")
    assert response.status_code == 200
    body = response.json()
    assert "LOOM-020" in body["rule_ids"]
    assert body["engine_version"] == "1.0.0"


def test_bundled_sample_preserves_attribution_and_runs(client: TestClient):
    samples = client.get("/api/samples")
    assert samples.status_code == 200
    assert any(item["id"] == "denim_jacket" for item in samples.json())

    response = client.post("/api/samples/denim_jacket/analyse")
    assert response.status_code == 201, response.text
    body = response.json()
    assert len(body["images"]) == 6
    assert all(image["attribution"] for image in body["images"])
    assert any(image["source_url"] for image in body["images"])

    status = client.get(f"/api/analyses/{body['id']}/status").json()
    assert status["status"] == "complete"
    record = client.get(f"/api/analyses/{body['id']}").json()
    assert record["images"][1]["source_url"].startswith("https://commons.wikimedia.org/")
    client.delete(f"/api/analyses/{body['id']}")


def test_qr_code_endpoint(client: TestClient):
    response = client.get("/api/qr", params={"url": "https://example.com/fabricspec"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content[:8] == b"\x89PNG\r\n\x1a\n"
    bad = client.get("/api/qr", params={"url": "javascript:alert(1)"})
    assert bad.status_code == 400
