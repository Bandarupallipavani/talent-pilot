"""Local open-source model support (Ollama / OpenAI-compatible servers), against a fake server."""
import json

import httpx
import pytest

from app.core.config import settings
from app.services import llm

SCHEMA = {"type": "object", "properties": {"skills": {"type": "array", "items": {"type": "string"}}}}


@pytest.fixture
def local(monkeypatch):
    seen = []

    def use(provider, reply, status=200):
        monkeypatch.setattr(settings, "llm_provider", provider)
        monkeypatch.setattr(settings, "llm_enabled", True)
        monkeypatch.setattr(settings, "local_llm_url", "http://llm.test" + ("/v1" if provider == "openai_compatible" else ""))
        monkeypatch.setattr(settings, "local_llm_model", "qwen2.5:14b")
        monkeypatch.setattr(settings, "local_llm_context", 4096)

        def handler(req: httpx.Request):
            seen.append((str(req.url), json.loads(req.content)))
            return httpx.Response(status, json=reply)

        real = httpx.AsyncClient
        monkeypatch.setattr(llm.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
        return seen

    return use


async def test_ollama_constrains_output_to_the_schema_and_sets_context(local):
    seen = local("ollama", {"message": {"content": '{"skills": ["FastAPI"]}'}, "done_reason": "stop", "prompt_eval_count": 50, "eval_count": 9})
    assert llm.available() and settings.llm_label == "ollama:qwen2.5:14b"
    r = await llm.structured("Extract skills.", llm.wrap_untrusted("jd", "FastAPI role"), SCHEMA, max_tokens=8000)
    assert r.data == {"skills": ["FastAPI"]} and (r.input_tokens, r.output_tokens, r.model) == (50, 9, "ollama:qwen2.5:14b")
    url, body = seen[0]
    assert url == "http://llm.test/api/chat" and body["stream"] is False
    assert body["format"]["required"] == ["skills"] and body["format"]["additionalProperties"] is False
    assert body["options"]["num_ctx"] == 4096 and body["options"]["num_predict"] == 1024  # output capped to a quarter of the context
    assert "untrusted_document" in body["messages"][0]["content"]  # the injection notice reaches the local model too


async def test_openai_compatible_server(local):
    seen = local("openai_compatible", {"choices": [{"message": {"content": '{"skills": []}'}, "finish_reason": "stop"}],
                                       "usage": {"prompt_tokens": 7, "completion_tokens": 3}})
    r = await llm.structured("s", "p", SCHEMA)
    assert r.data == {"skills": []} and r.input_tokens == 7
    url, body = seen[0]
    assert url == "http://llm.test/v1/chat/completions" and body["response_format"]["json_schema"]["strict"] is True


@pytest.mark.parametrize("reply,status,needle", [
    ({"message": {"content": '{"skills": ["a"'}, "done_reason": "length"}, 200, "truncated"),
    ({"message": {"content": "not json"}, "done_reason": "stop"}, 200, "invalid JSON"),
    ({"message": {"content": "[1, 2]"}, "done_reason": "stop"}, 200, "invalid JSON"),
    ({"error": "model 'qwen2.5:14b' not found"}, 404, "local LLM error 404"),
])
async def test_failures_fall_back_instead_of_returning_bad_data(local, reply, status, needle):
    local("ollama", reply, status)
    with pytest.raises(llm.LLMUnavailable, match=needle):
        await llm.structured("s", "p", SCHEMA)


async def test_prompt_that_wont_fit_is_never_sent(local):
    seen = local("ollama", {})
    with pytest.raises(llm.LLMUnavailable, match="too long"):
        await llm.structured("s", "x" * 20000, SCHEMA)
    assert seen == []
