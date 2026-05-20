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

# gpt-image-1 が受け付ける値（2026-05 時点。OpenAI 側の対応値変更時はここを更新）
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
        # 部分書き込みファイルは残りうるが gallery には登録されない（個人ツール許容）
        raise HTTPException(status_code=500, detail="画像の保存に失敗しました")

    entry = {
        "id": entry_id,
        "created_at": _now_iso(),
        "prompt": prompt,
        "model": "gpt-image-1",
        "size": req.size,
        "quality": req.quality,
        "n": len(files),
        "output_format": "png",
        "files": files,
    }
    if usage is not None:
        entry["usage"] = usage

    try:
        gallery.append_entry(OUTPUT_DIR, entry)
    except OSError:
        raise HTTPException(status_code=500, detail="ギャラリーの保存に失敗しました")
    return entry


@app.get("/api/gallery")
def get_gallery():
    return gallery.list_gallery(OUTPUT_DIR)


# StaticFiles は存在しないディレクトリを毎リクエストで stat して 500 を
# 出すため、画像配信ディレクトリを起動時に必ず用意する。
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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
