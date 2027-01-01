"""Muse-Glimmer on the vLLM backend: its own request settings, and no silent empty answers."""
import json

import httpx
import pytest

from emotionsim.llm.base import LLMMessage
from emotionsim.llm.vllm import VLLMClient

QUESTION = [LLMMessage(role="user", content="What is 13+29?")]


def _client(model: str, content: str | None, finish_reason: str, seen: list[dict]) -> VLLMClient:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen.append(payload)
        if not payload["stream"]:
            choice = {"message": {"content": content}, "finish_reason": finish_reason}
            return httpx.Response(200, json={"choices": [choice]})
        chunks = [{"choices": [{"delta": {"reasoning_content": "Adding."}}]}]
        if content:
            chunks.append({"choices": [{"delta": {"content": content}}]})
        chunks.append({"choices": [{"delta": {}, "finish_reason": finish_reason}]})
        body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
        return httpx.Response(200, text=body)

    client = VLLMClient(base_url="http://muse.test", default_model=model)
    client.http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return client


async def _ignore(chunk: str) -> None:
    pass


@pytest.mark.parametrize("stream_callback", [None, _ignore])
async def test_muse_glimmer_request_settings(stream_callback):
    seen: list[dict] = []
    client = _client("muse-glimmer", "42", "stop", seen)
    try:
        response = await client.generate(QUESTION, max_tokens=256, stream_callback=stream_callback)
        await client.generate(QUESTION, max_tokens=8192, stream_callback=stream_callback)
    finally:
        await client.close()

    assert response.content == "42"
    assert [payload["max_tokens"] for payload in seen] == [4096, 8192]
    assert seen[0]["reasoning_effort"] == "low"
    assert "temperature" not in seen[0]


@pytest.mark.parametrize("stream_callback", [None, _ignore])
@pytest.mark.parametrize("finish_reason, message", [("length", "used all 8192 max_tokens"), ("stop", "finish_reason=stop")])
async def test_muse_glimmer_without_an_answer_is_an_error(stream_callback, finish_reason, message):
    seen: list[dict] = []
    client = _client("muse-glimmer", None, finish_reason, seen)
    try:
        with pytest.raises(RuntimeError, match=message):
            await client.generate(QUESTION, stream_callback=stream_callback)
    finally:
        await client.close()

    assert len(seen) == 1


async def test_other_models_keep_their_request_settings():
    seen: list[dict] = []
    client = _client("Qwen/Qwen3.5-4B", "42", "stop", seen)
    try:
        await client.generate(QUESTION, temperature=0.3, max_tokens=256)
    finally:
        await client.close()

    assert seen[0]["max_tokens"] == 256
    assert seen[0]["temperature"] == 0.3
    assert "reasoning_effort" not in seen[0]
