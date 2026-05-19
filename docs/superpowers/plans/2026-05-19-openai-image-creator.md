# OpenAI 画像生成 Web アプリ 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** OpenAI `gpt-image-1` を使い、ブラウザからプロンプトで画像を生成・保存・ギャラリー閲覧できるローカル個人用 Web アプリを実装する。

**Architecture:** FastAPI バックエンドが `/api/generate`・`/api/gallery` を提供し、生成画像を `output/` に PNG 保存、メタデータを `output/gallery.json` に原子的追記する。`openai_client.py`（API 呼出・base64 デコード・エラーマッピング）と `gallery.py`（保存）を独立ユニットに分離し、`main.py` は検証とルーティングに専念。フロントは素の HTML/JS を StaticFiles で配信。

**Tech Stack:** Python 3.10+, FastAPI, uvicorn, openai SDK, python-dotenv, pytest（ライブ API 呼出なし・全モック）

---

## 設計参照

`docs/superpowers/specs/2026-05-19-openai-image-creator-design.md`

## ファイル構成

| ファイル | 責務 |
|---|---|
| `requirements.txt` | 依存定義 |
| `pytest.ini` | pytest 設定（pythonpath, testpaths） |
| `.env.example` | APIキー設定例 |
| `gallery.py` | gallery.json の読込・原子的追記・新しい順整列・ID生成（純粋寄り、I/Oのみ） |
| `openai_client.py` | OpenAI 画像生成呼出・base64デコード・エラーマッピング（ネットワーク隔離） |
| `main.py` | FastAPI アプリ・入力検証・ルーティング・静的配信 |
| `static/index.html` | UI 構造 |
| `static/app.js` | フォーム送信・ギャラリー描画・エラー表示 |
| `static/style.css` | スタイル |
| `tests/test_gallery.py` | gallery.py のユニットテスト |
| `tests/test_openai_client.py` | openai_client.py のユニットテスト（モック） |
| `tests/test_main.py` | ルートのテスト（TestClient + モック） |
| `README.md` | セットアップ・起動・手動スモークテスト手順 |

注: `.gitignore`（`output/`・`.env` 除外）は作成済み。

---

## Task 1: プロジェクト雛形と設定

**Files:**
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `.env.example`
- Create: `static/.gitkeep`
- Create: `tests/.gitkeep`

- [ ] **Step 1: requirements.txt を作成**

```text
fastapi
uvicorn[standard]
openai
python-dotenv
pytest
httpx
```

- [ ] **Step 2: pytest.ini を作成**

```ini
[pytest]
pythonpath = .
testpaths = tests
```

- [ ] **Step 3: .env.example を作成**

```text
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxx
```

- [ ] **Step 4: ディレクトリ用プレースホルダを作成**

`static/.gitkeep` と `tests/.gitkeep` を空ファイルで作成（`output/` は実行時生成・gitignore 済みのため作らない）。

- [ ] **Step 5: 依存をインストール**

Run: `python3 -m pip install -r requirements.txt`
Expected: fastapi / uvicorn / openai / python-dotenv / pytest / httpx が導入される

- [ ] **Step 6: pytest が起動することを確認**

Run: `python3 -m pytest -q`
Expected: テスト未収集（`no tests ran`）でエラーなく終了

- [ ] **Step 7: コミット**

```bash
git add requirements.txt pytest.ini .env.example static/.gitkeep tests/.gitkeep
git commit -m "$(cat <<'EOF'
chore: プロジェクト雛形と依存・pytest設定を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## Task 2: gallery.py（履歴の保存・読込）

**Files:**
- Create: `gallery.py`
- Test: `tests/test_gallery.py`

- [ ] **Step 1: 失敗するテストを書く（読込・追記・整列・原子的書込・ID）**

`tests/test_gallery.py`:

```python
import re
from pathlib import Path

import gallery


def test_read_missing_returns_empty(tmp_path):
    assert gallery.read_gallery(tmp_path) == []


def test_read_corrupted_returns_empty(tmp_path):
    (tmp_path / "gallery.json").write_text("{ not json", encoding="utf-8")
    assert gallery.read_gallery(tmp_path) == []


def test_read_non_list_returns_empty(tmp_path):
    (tmp_path / "gallery.json").write_text('{"a": 1}', encoding="utf-8")
    assert gallery.read_gallery(tmp_path) == []


def test_append_creates_dir_and_file(tmp_path):
    target = tmp_path / "out"
    gallery.append_entry(target, {"id": "20260519-000001-aaaa"})
    assert (target / "gallery.json").exists()
    assert gallery.read_gallery(target) == [{"id": "20260519-000001-aaaa"}]


def test_append_roundtrip_multiple(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    gallery.append_entry(tmp_path, {"id": "20260519-000002-bbbb"})
    ids = [e["id"] for e in gallery.read_gallery(tmp_path)]
    assert ids == ["20260519-000001-aaaa", "20260519-000002-bbbb"]


def test_list_gallery_newest_first(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    gallery.append_entry(tmp_path, {"id": "20260520-120000-bbbb"})
    ids = [e["id"] for e in gallery.list_gallery(tmp_path)]
    assert ids == ["20260520-120000-bbbb", "20260519-000001-aaaa"]


def test_append_leaves_no_tmp_file(tmp_path):
    gallery.append_entry(tmp_path, {"id": "20260519-000001-aaaa"})
    leftovers = list(Path(tmp_path).glob("*.tmp"))
    assert leftovers == []


def test_new_id_format_and_unique():
    a = gallery.new_id()
    b = gallery.new_id()
    assert re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{4}", a)
    assert a != b
```

- [ ] **Step 2: テストが失敗することを確認**

Run: `python3 -m pytest tests/test_gallery.py -q`
Expected: FAIL（`ModuleNotFoundError: No module named 'gallery'`）

- [ ] **Step 3: gallery.py を実装**

`gallery.py`:

```python
import json
import os
import secrets
from datetime import datetime
from pathlib import Path


def gallery_path(output_dir):
    return Path(output_dir) / "gallery.json"


def read_gallery(output_dir):
    """保存済みエントリを保存順のリストで返す。欠損・破損・非リストは []。"""
    path = gallery_path(output_dir)
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return data


def list_gallery(output_dir):
    """id 降順（新しい順）でエントリを返す。"""
    entries = read_gallery(output_dir)
    return sorted(entries, key=lambda e: e.get("id", ""), reverse=True)


def append_entry(output_dir, entry):
    """エントリを追記し、一時ファイル + os.replace で原子的に永続化する。"""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    entries = read_gallery(out)
    entries.append(entry)
    path = gallery_path(out)
    tmp = path.parent / (path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def new_id(now=None):
    """20260519-153012-ab12 形式（辞書順=時系列 + ランダム接尾辞）の ID を返す。"""
    now = now or datetime.now().astimezone()
    return now.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
```

- [ ] **Step 4: テストが通ることを確認**

Run: `python3 -m pytest tests/test_gallery.py -q`
Expected: PASS（8 passed）

- [ ] **Step 5: コミット**

```bash
git add gallery.py tests/test_gallery.py
git commit -m "$(cat <<'EOF'
feat: gallery.json の読込・原子的追記・整列・ID生成を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## Task 3: openai_client.py（OpenAI 呼出・デコード・エラーマッピング）

**Files:**
- Create: `openai_client.py`
- Test: `tests/test_openai_client.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_openai_client.py`:

```python
import base64
from types import SimpleNamespace

import pytest

import openai_client


class FakeImages:
    def __init__(self, result=None, exc=None):
        self.result = result
        self.exc = exc
        self.called_with = None

    def generate(self, **kwargs):
        self.called_with = kwargs
        if self.exc is not None:
            raise self.exc
        return self.result


class FakeClient:
    def __init__(self, images):
        self.images = images


# _map_error は type(e).__name__ で分岐するため、同名のダミー例外で検証する
class AuthenticationError(Exception):
    pass


class RateLimitError(Exception):
    pass


class APIConnectionError(Exception):
    pass


class BadRequestError(Exception):
    pass


def _result(b64_list, usage=None):
    data = [SimpleNamespace(b64_json=b) for b in b64_list]
    return SimpleNamespace(data=data, usage=usage)


def test_generate_passes_params_and_decodes():
    raw = b"\x89PNG fake bytes"
    b64 = base64.b64encode(raw).decode()
    images_obj = FakeImages(result=_result([b64]))
    client = FakeClient(images_obj)

    imgs, usage = openai_client.generate_images(
        prompt="cat", size="1024x1024", quality="high", n=1, client=client
    )

    assert imgs == [raw]
    assert usage is None
    assert images_obj.called_with == {
        "model": "gpt-image-1",
        "prompt": "cat",
        "size": "1024x1024",
        "quality": "high",
        "n": 1,
    }


def test_generate_includes_usage_model_dump():
    raw = b"img"
    b64 = base64.b64encode(raw).decode()
    usage_obj = SimpleNamespace(model_dump=lambda: {"total_tokens": 42})
    client = FakeClient(FakeImages(result=_result([b64], usage=usage_obj)))

    _, usage = openai_client.generate_images(
        prompt="x", size="1024x1024", quality="auto", n=1, client=client
    )
    assert usage == {"total_tokens": 42}


def test_missing_b64_raises():
    client = FakeClient(FakeImages(result=_result([None])))
    with pytest.raises(openai_client.ImageGenerationError) as ei:
        openai_client.generate_images(
            prompt="x", size="1024x1024", quality="auto", n=1, client=client
        )
    assert ei.value.status == 502


@pytest.mark.parametrize(
    "exc_cls,status,fragment",
    [
        (AuthenticationError, 502, "APIキー"),
        (RateLimitError, 502, "混雑"),
        (APIConnectionError, 502, "接続"),
        (BadRequestError, 400, "拒否"),
        (ValueError, 502, "失敗"),
    ],
)
def test_error_mapping(exc_cls, status, fragment):
    client = FakeClient(FakeImages(exc=exc_cls("boom")))
    with pytest.raises(openai_client.ImageGenerationError) as ei:
        openai_client.generate_images(
            prompt="x", size="1024x1024", quality="auto", n=1, client=client
        )
    assert ei.value.status == status
    assert fragment in ei.value.message


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(openai_client.ImageGenerationError) as ei:
        openai_client.generate_images(
            prompt="x", size="1024x1024", quality="auto", n=1
        )
    assert ei.value.status == 500
    assert "OPENAI_API_KEY" in ei.value.message
```

- [ ] **Step 2: テストが失敗することを確認**

Run: `python3 -m pytest tests/test_openai_client.py -q`
Expected: FAIL（`ModuleNotFoundError: No module named 'openai_client'`）

- [ ] **Step 3: openai_client.py を実装**

`openai_client.py`:

```python
import base64
import os

from openai import OpenAI


class ImageGenerationError(Exception):
    """ユーザー向けメッセージと HTTP ステータス目安を持つエラー。"""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.message = message
        self.status = status


def _make_client():
    if not os.environ.get("OPENAI_API_KEY"):
        raise ImageGenerationError(
            "OPENAI_API_KEY が設定されていません。.env を確認してください",
            status=500,
        )
    return OpenAI()


def _map_error(e):
    name = type(e).__name__
    if name == "AuthenticationError":
        return ImageGenerationError("APIキーを確認してください", status=502)
    if name == "RateLimitError":
        return ImageGenerationError(
            "混雑中です。少し待って再試行してください", status=502
        )
    if name in ("APIConnectionError", "APITimeoutError"):
        return ImageGenerationError(
            "接続に失敗しました。再試行してください", status=502
        )
    if name == "BadRequestError":
        return ImageGenerationError(
            f"リクエストが拒否されました: {e}", status=400
        )
    return ImageGenerationError("画像生成に失敗しました", status=502)


def _usage_to_dict(usage):
    if usage is None:
        return None
    if hasattr(usage, "model_dump"):
        try:
            return usage.model_dump()
        except Exception:
            pass
    if isinstance(usage, dict):
        return usage
    return {"total_tokens": getattr(usage, "total_tokens", None)}


def generate_images(prompt, size, quality, n, client=None):
    """OpenAI 画像生成を呼び、(画像バイト列のリスト, usage|None) を返す。

    失敗時は ImageGenerationError（ユーザー向けメッセージ付き）を送出する。
    """
    client = client or _make_client()
    try:
        result = client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
        )
    except ImageGenerationError:
        raise
    except Exception as e:
        raise _map_error(e)

    images = []
    for item in result.data:
        b64 = getattr(item, "b64_json", None)
        if not b64:
            raise ImageGenerationError(
                "画像データを取得できませんでした", status=502
            )
        images.append(base64.b64decode(b64))

    return images, _usage_to_dict(getattr(result, "usage", None))
```

- [ ] **Step 4: テストが通ることを確認**

Run: `python3 -m pytest tests/test_openai_client.py -q`
Expected: PASS（9 passed）

- [ ] **Step 5: コミット**

```bash
git add openai_client.py tests/test_openai_client.py
git commit -m "$(cat <<'EOF'
feat: OpenAI画像生成ラッパ（base64デコード・エラーマッピング）を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## Task 4: main.py（FastAPI ルートと検証）

**Files:**
- Create: `main.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_main.py`:

```python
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


def test_bad_n_400(client):
    r = client.post("/api/generate", json={"prompt": "cat", "n": 9})
    assert r.status_code == 400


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
```

- [ ] **Step 2: テストが失敗することを確認**

Run: `python3 -m pytest tests/test_main.py -q`
Expected: FAIL（`ModuleNotFoundError: No module named 'main'`）

- [ ] **Step 3: main.py を実装**

`main.py`:

```python
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import gallery
import openai_client

load_dotenv()

OUTPUT_DIR = Path("output")
STATIC_DIR = Path("static")

ALLOWED_SIZES = {"1024x1024", "1024x1536", "1536x1024"}
ALLOWED_QUALITIES = {"low", "medium", "high", "auto"}

if not os.environ.get("OPENAI_API_KEY"):
    print(
        "[警告] OPENAI_API_KEY が未設定です。.env を確認してください",
        file=sys.stderr,
    )

app = FastAPI()


class GenerateRequest(BaseModel):
    prompt: str
    size: str = "1024x1024"
    quality: str = "auto"
    n: int = 1


@app.exception_handler(HTTPException)
async def _http_exc_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(RequestValidationError)
async def _validation_exc_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "入力が不正です"})


def _now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


@app.post("/api/generate")
def generate(req: GenerateRequest):
    prompt = req.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="プロンプトを入力してください")
    if req.size not in ALLOWED_SIZES:
        raise HTTPException(status_code=400, detail="サイズが不正です")
    if req.quality not in ALLOWED_QUALITIES:
        raise HTTPException(status_code=400, detail="品質が不正です")
    if not (1 <= req.n <= 4):
        raise HTTPException(status_code=400, detail="枚数は1〜4で指定してください")

    try:
        images, usage = openai_client.generate_images(
            prompt=prompt, size=req.size, quality=req.quality, n=req.n
        )
    except openai_client.ImageGenerationError as e:
        raise HTTPException(status_code=e.status, detail=e.message)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    entry_id = gallery.new_id()
    files = []
    try:
        for idx, data in enumerate(images):
            fname = f"{entry_id}-{idx}.png"
            with open(OUTPUT_DIR / fname, "wb") as f:
                f.write(data)
            files.append(fname)
    except OSError:
        raise HTTPException(status_code=500, detail="画像の保存に失敗しました")

    entry = {
        "id": entry_id,
        "created_at": _now_iso(),
        "prompt": prompt,
        "model": "gpt-image-1",
        "size": req.size,
        "quality": req.quality,
        "n": req.n,
        "output_format": "png",
        "files": files,
    }
    if usage is not None:
        entry["usage"] = usage

    gallery.append_entry(OUTPUT_DIR, entry)
    return entry


@app.get("/api/gallery")
def get_gallery():
    return gallery.list_gallery(OUTPUT_DIR)


app.mount(
    "/images",
    StaticFiles(directory=str(OUTPUT_DIR), check_dir=False),
    name="images",
)
app.mount(
    "/",
    StaticFiles(directory=str(STATIC_DIR), html=True, check_dir=False),
    name="static",
)
```

- [ ] **Step 4: テストが通ることを確認**

Run: `python3 -m pytest tests/test_main.py -q`
Expected: PASS（7 passed）

- [ ] **Step 5: 全テストが通ることを確認**

Run: `python3 -m pytest -q`
Expected: PASS（24 passed）

- [ ] **Step 6: コミット**

```bash
git add main.py tests/test_main.py
git commit -m "$(cat <<'EOF'
feat: FastAPIルート（生成・ギャラリー・検証・静的配信）を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## Task 5: フロントエンド（静的ファイル）

**Files:**
- Create: `static/index.html`
- Create: `static/app.js`
- Create: `static/style.css`
- Modify: `tests/test_main.py`（`/` 配信テストを追加）

- [ ] **Step 1: 失敗するテストを追加**

`tests/test_main.py` の末尾に追記:

```python
def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<title" in r.text
```

- [ ] **Step 2: テストが失敗することを確認**

Run: `python3 -m pytest tests/test_main.py::test_index_served -q`
Expected: FAIL（404 — static/index.html 未作成）

- [ ] **Step 3: static/index.html を作成**

`static/index.html`:

```html
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>画像ジェネレーター</title>
  <link rel="stylesheet" href="/style.css">
</head>
<body>
  <h1>画像ジェネレーター</h1>

  <div id="error" class="error hidden"></div>

  <form id="gen-form">
    <label>プロンプト
      <textarea id="prompt" rows="3" required></textarea>
    </label>
    <div class="controls">
      <label>サイズ
        <select id="size">
          <option value="1024x1024">1024x1024（正方形）</option>
          <option value="1024x1536">1024x1536（縦長）</option>
          <option value="1536x1024">1536x1024（横長）</option>
        </select>
      </label>
      <label>品質
        <select id="quality">
          <option value="auto">auto</option>
          <option value="low">low</option>
          <option value="medium">medium</option>
          <option value="high">high</option>
        </select>
      </label>
      <label>枚数
        <input id="n" type="number" min="1" max="4" value="1">
      </label>
    </div>
    <button id="submit" type="submit">生成</button>
  </form>

  <section>
    <h2>結果</h2>
    <div id="result" class="grid"></div>
  </section>

  <section>
    <h2>履歴</h2>
    <div id="gallery" class="grid"></div>
  </section>

  <script src="/app.js"></script>
</body>
</html>
```

- [ ] **Step 4: static/style.css を作成**

`static/style.css`:

```css
* { box-sizing: border-box; }
body { font-family: system-ui, sans-serif; max-width: 960px; margin: 0 auto; padding: 1.5rem; }
h1 { font-size: 1.4rem; }
form { display: flex; flex-direction: column; gap: 0.75rem; margin-bottom: 1.5rem; }
textarea { width: 100%; font: inherit; padding: 0.5rem; }
.controls { display: flex; gap: 1rem; flex-wrap: wrap; }
.controls label { display: flex; flex-direction: column; font-size: 0.85rem; }
button { padding: 0.6rem 1.2rem; font: inherit; cursor: pointer; align-self: flex-start; }
button:disabled { opacity: 0.5; cursor: progress; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 1rem; }
.card { border: 1px solid #ddd; border-radius: 6px; padding: 0.5rem; font-size: 0.8rem; }
.card img { width: 100%; height: auto; display: block; border-radius: 4px; }
.card .meta { color: #555; margin-top: 0.4rem; word-break: break-word; }
.error { background: #fde2e2; color: #a40000; padding: 0.75rem; border-radius: 6px; margin-bottom: 1rem; }
.hidden { display: none; }
```

- [ ] **Step 5: static/app.js を作成**

注: XSS 防止のため `innerHTML` は使わず、`createElement` / `textContent` / `replaceChildren` で DOM を構築する。

`static/app.js`:

```javascript
const form = document.getElementById("gen-form");
const submitBtn = document.getElementById("submit");
const errorBox = document.getElementById("error");
const resultBox = document.getElementById("result");
const galleryBox = document.getElementById("gallery");

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function clearError() {
  errorBox.textContent = "";
  errorBox.classList.add("hidden");
}

function createCard(entry) {
  const card = document.createElement("div");
  card.className = "card";

  entry.files.forEach((f) => {
    const url = "/images/" + encodeURIComponent(f);
    const a = document.createElement("a");
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener";
    const img = document.createElement("img");
    img.src = url;
    img.alt = "generated";
    a.appendChild(img);
    card.appendChild(a);
  });

  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent =
    entry.prompt +
    " — " +
    entry.size +
    " / " +
    entry.quality +
    " / " +
    entry.created_at;
  card.appendChild(meta);
  return card;
}

async function loadGallery() {
  try {
    const res = await fetch("/api/gallery");
    const entries = await res.json();
    galleryBox.replaceChildren(...entries.map(createCard));
  } catch (e) {
    /* ギャラリー取得失敗は致命的でないため無視 */
  }
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  clearError();
  submitBtn.disabled = true;
  submitBtn.textContent = "生成中…";
  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: document.getElementById("prompt").value,
        size: document.getElementById("size").value,
        quality: document.getElementById("quality").value,
        n: Number(document.getElementById("n").value),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "生成に失敗しました");
    } else {
      resultBox.replaceChildren(createCard(data));
      await loadGallery();
    }
  } catch (e) {
    showError("通信に失敗しました。再試行してください");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "生成";
  }
});

loadGallery();
```

- [ ] **Step 6: テストが通ることを確認**

Run: `python3 -m pytest -q`
Expected: PASS（25 passed）

- [ ] **Step 7: コミット**

```bash
git add static/index.html static/app.js static/style.css tests/test_main.py
git commit -m "$(cat <<'EOF'
feat: フロントエンド（生成フォーム・結果・履歴ギャラリー）を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## Task 6: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: README.md を作成**

`README.md`:

````markdown
# gpt-image-creator

OpenAI `gpt-image-1` を使う、ローカル個人用の画像生成 Web アプリ。

## 注意（課金）

OpenAI の画像生成 API は**有料（トークンベースの従量課金）**です。単価は
モデル・バージョンで変わるため、利用前に必ず公式の価格ページで確認して
ください。本アプリにコスト制御機能はありません。

## セットアップ

```
python3 -m pip install -r requirements.txt
cp .env.example .env
# .env を編集して OPENAI_API_KEY を設定
```

## 起動

```
uvicorn main:app
```

ブラウザで http://127.0.0.1:8000 を開く。

## 使い方

プロンプトを入力し、サイズ・品質・枚数を選んで「生成」。生成画像は
`output/` に PNG 保存され、`output/gallery.json` に履歴が記録されます。
履歴は画面下部のギャラリーに新しい順で表示されます。

## テスト

```
python3 -m pytest -q
```

テストは OpenAI API を呼びません（全てモック。課金なし）。

## 手動スモークテスト（実 API・課金あり）

1. `.env` に有効な `OPENAI_API_KEY` を設定
2. `uvicorn main:app` で起動
3. ブラウザで簡単なプロンプト（例: `a red apple`）を枚数 1・品質 low で生成
4. 画像が表示され、`output/` にファイルと `gallery.json` が作られることを確認
````

- [ ] **Step 2: コミット**

```bash
git add README.md
git commit -m "$(cat <<'EOF'
docs: READMEにセットアップ・起動・スモークテスト手順を追加

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
EOF
)"
```

---

## セルフレビュー結果

**1. Spec カバレッジ**

| Spec 要件 | 実装タスク |
|---|---|
| テキスト→画像生成 | Task 3, 4 |
| 生成パラメータ調整（サイズ/品質/枚数） | Task 4（検証）, Task 5（UI） |
| 履歴・ギャラリー（ローカル保存・新しい順） | Task 2, 4（`/api/gallery`）, 5（描画） |
| `gpt-image-1`・base64デコード保存 | Task 3 |
| gallery.json スキーマ | Task 4（entry 生成）, Task 2（保存） |
| 原子的書込 | Task 2（tmp + os.replace） |
| エラー処理（検証400 / API各種 / 保存500 / 鍵未設定） | Task 3（マッピング）, Task 4（検証・ハンドラ） |
| `{"error": ...}` 形式 | Task 4（例外ハンドラ） |
| テスト方針（ライブ呼出なし・全モック） | Task 2,3,4 全てモック/tmp_path |
| 起動・利用方法（README） | Task 6 |
| 出力 PNG 固定 / コスト制御なし | Task 4（png 固定）, README 注記 |

ギャップなし。

**2. プレースホルダ走査**: TBD/TODO/曖昧な「適切に処理」等なし。各コードステップに完全なコードを記載。

**3. 型・名称整合性**: `ImageGenerationError(message, status)` と属性 `.message`/`.status` は Task 3 定義と Task 4 利用で一致。`generate_images(prompt, size, quality, n, client=None)` の署名は Task 3 実装・Task 4 モック・テストで一致。`gallery.new_id`/`read_gallery`/`list_gallery`/`append_entry` の名称は Task 2 定義と Task 4 利用で一致。`OUTPUT_DIR` を Task 4 でモジュールグローバル化し、テストで monkeypatch する前提も整合。XSS 対策として `app.js` は `innerHTML` 不使用。

問題なし。
