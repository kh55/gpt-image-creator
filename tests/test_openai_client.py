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


def test_none_data_raises():
    client = FakeClient(FakeImages(result=SimpleNamespace(data=None, usage=None)))
    with pytest.raises(openai_client.ImageGenerationError) as ei:
        openai_client.generate_images(
            prompt="x", size="1024x1024", quality="auto", n=1, client=client
        )
    assert ei.value.status == 502
