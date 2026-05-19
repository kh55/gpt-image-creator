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

    if not result.data:
        raise ImageGenerationError(
            "画像データを取得できませんでした", status=502
        )

    images = []
    for item in result.data:
        b64 = getattr(item, "b64_json", None)
        if not b64:
            raise ImageGenerationError(
                "画像データを取得できませんでした", status=502
            )
        images.append(base64.b64decode(b64))

    return images, _usage_to_dict(getattr(result, "usage", None))
