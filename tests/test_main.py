import json

import pytest
from fastapi.testclient import TestClient

import main
import openai_client


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
    return TestClient(main.app)


def test_empty_prompt_400(client):
    r = client.post("/api/generate", json={"prompt": "   "})
    assert r.status_code == 400
    assert "error" in r.json()


def test_bad_size_400(client):
    r = client.post("/api/generate", json={"prompt": "cat", "size": "999x999"})
    assert r.status_code == 400
    assert "error" in r.json()


def test_bad_quality_400(client):
    r = client.post(
        "/api/generate", json={"prompt": "cat", "quality": "ultra"}
    )
    assert r.status_code == 400
    assert "error" in r.json()


def test_bad_n_400(client):
    r = client.post("/api/generate", json={"prompt": "cat", "n": 9})
    assert r.status_code == 400
    assert "error" in r.json()


def test_generate_success(client, tmp_path, monkeypatch):
    def fake_generate(prompt, size, quality, n, client=None):
        return [b"PNGDATA0", b"PNGDATA1"], {"total_tokens": 7}

    monkeypatch.setattr(openai_client, "generate_images", fake_generate)

    r = client.post(
        "/api/generate",
        json={"prompt": "cat", "size": "1024x1024", "quality": "high", "n": 2},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["prompt"] == "cat"
    assert body["model"] == "gpt-image-1"
    assert len(body["files"]) == 2
    assert body["usage"] == {"total_tokens": 7}

    for fname in body["files"]:
        assert (tmp_path / fname).exists()

    gallery_json = json.loads((tmp_path / "gallery.json").read_text("utf-8"))
    assert len(gallery_json) == 1
    assert gallery_json[0]["id"] == body["id"]


def test_generate_api_error_maps_status(client, monkeypatch):
    def boom(prompt, size, quality, n, client=None):
        raise openai_client.ImageGenerationError("拒否されました", status=400)

    monkeypatch.setattr(openai_client, "generate_images", boom)
    r = client.post("/api/generate", json={"prompt": "cat"})
    assert r.status_code == 400
    assert r.json()["error"] == "拒否されました"


def test_gallery_endpoint_newest_first(client, monkeypatch):
    def fake_generate(prompt, size, quality, n, client=None):
        return [b"D"], None

    monkeypatch.setattr(openai_client, "generate_images", fake_generate)
    client.post("/api/generate", json={"prompt": "first"})
    client.post("/api/generate", json={"prompt": "second"})

    r = client.get("/api/gallery")
    assert r.status_code == 200
    prompts = [e["prompt"] for e in r.json()]
    assert prompts == ["second", "first"]


def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<title" in r.text
    assert "画像ジェネレーター" in r.text
