import json
from types import SimpleNamespace

import httpx2
import pytest
import pytest_asyncio
from diskcache import Cache
from openai import AsyncOpenAI
from openai.types.responses import Response
from pydantic import BaseModel

from jg.coop.lib import cache, llm, mutations
from jg.coop.lib.llm import (
    describe_response,
    is_empty_incomplete_response,
    is_requests_rate_limit_error,
    is_tokens_rate_limit_error,
    parse_llm_json,
)
from jg.coop.sync.jobs_scraped.pipelines import llm_opinion


class Result(BaseModel):
    value: int


@pytest.mark.parametrize(
    "type_, message, expected",
    [
        ("requests", "too many requests", True),
        ("requests", "requests per day exceeded", False),
        ("tokens", "too many requests", False),
    ],
)
def test_is_requests_rate_limit_error(type_, message, expected):
    error = SimpleNamespace(type=type_, message=message)

    assert is_requests_rate_limit_error(error) is expected


@pytest.mark.parametrize(
    "type_, expected",
    [
        ("tokens", True),
        ("requests", False),
    ],
)
def test_is_tokens_rate_limit_error(type_, expected):
    error = SimpleNamespace(type=type_, message="")

    assert is_tokens_rate_limit_error(error) is expected


@pytest.mark.parametrize(
    "text",
    [
        '{"value": 1}',
        '```json\n{"value": 1}\n```',
        'Here is the result:\n```json\n{"value": 1}\n```\nDone.',
        '```json\n{"value": 1}```',
        '```JSON\n{"value": 1}\n```',
        '```json {"value": 1} ```',
    ],
)
def test_parse_llm_json(text):
    assert parse_llm_json(text, Result) == Result(value=1)


@pytest.mark.parametrize(
    "status, reason, text, expected",
    [
        ("incomplete", "max_output_tokens", "", True),
        ("completed", None, "", False),
        ("incomplete", "max_output_tokens", '{"value": 1}', False),
    ],
)
def test_is_empty_incomplete_response(status, reason, text, expected):
    response = create_response(
        status=status,
        incomplete_details={"reason": reason} if reason else None,
        output=[message({"type": "output_text", "text": text, "annotations": []})]
        if text
        else [],
    )

    assert is_empty_incomplete_response(response) is expected


def create_response(**kwargs) -> Response:
    values = {
        "id": "resp",
        "created_at": 0,
        "model": "gpt-4.1",
        "object": "response",
        "output": [],
        "parallel_tool_calls": False,
        "tool_choice": "auto",
        "tools": [],
        "status": "completed",
    }
    values.update(kwargs)
    return Response.model_validate(values)


def message(*content: dict) -> dict:
    return {
        "type": "message",
        "id": "msg",
        "role": "assistant",
        "status": "completed",
        "content": list(content),
    }


def test_describe_response_empty():
    response = create_response()

    assert describe_response(response) == "status='completed', output_text='' (0 chars)"


def test_describe_response_incomplete():
    response = create_response(
        status="incomplete",
        incomplete_details={"reason": "max_output_tokens"},
    )

    assert "incomplete_reason='max_output_tokens'" in describe_response(response)


def test_describe_response_error():
    response = create_response(error={"code": "server_error", "message": "Boom"})

    assert "error='server_error': 'Boom'" in describe_response(response)


def test_describe_response_refusal():
    response = create_response(
        output=[message({"type": "refusal", "refusal": "No."})],
    )

    assert "refusal='No.'" in describe_response(response)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("", "output_text='' (0 chars)"),
        ('{"topics": []}', "output_text='{\"topics\": []}' (14 chars)"),
    ],
)
def test_describe_response_output_text(text, expected):
    response = create_response(
        output=[message({"type": "output_text", "text": text, "annotations": []})],
    )

    assert expected in describe_response(response)


@pytest_asyncio.fixture
async def requests_sent(monkeypatch, tmp_path, request):
    first_response = getattr(request, "param", "success")
    requests = []

    def respond(request):
        body = json.loads(request.content)
        requests.append(body)
        incomplete = first_response == "incomplete" and len(requests) == 1
        text = "" if incomplete else '{"reason":"OK","is_relevant":true}'
        if first_response == "invalid" and len(requests) == 1:
            text = "{}"
        response = create_response(
            model=body["model"],
            status="incomplete" if incomplete else "completed",
            incomplete_details={"reason": "max_output_tokens"} if incomplete else None,
            output=[message({"type": "output_text", "text": text, "annotations": []})],
            usage={
                "input_tokens": 120,
                "output_tokens": 10,
                "total_tokens": 130,
                "input_tokens_details": {"cached_tokens": 32, "cache_write_tokens": 0},
                "output_tokens_details": {"reasoning_tokens": 0},
            },
        )
        return httpx2.Response(200, json=response.model_dump(mode="json"))

    async with AsyncOpenAI(
        api_key="test",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(respond)),
    ) as client:
        monkeypatch.setattr(llm, "get_client", lambda: client)
        monkeypatch.setattr(llm, "count_tokens", lambda text: 1)
        # The production decorator captures the cache instance at import time.
        with Cache(tmp_path) as storage:
            storage.set(mutations.CACHE_KEY, {"openai"})
            monkeypatch.setattr(cache.get_cache(), "get", storage.get)
            monkeypatch.setattr(cache.get_cache(), "set", storage.set)
            yield requests


@pytest.mark.asyncio
@pytest.mark.parametrize("requests_sent", ["incomplete"], indirect=True)
async def test_job_opinion_uses_luna_even_for_fallback(requests_sent, caplog):
    caplog.set_level("INFO", logger=llm.logger.name)
    item = await llm_opinion.process(
        {"title": "Private title", "description_text": "Private description"}
    )

    assert item["llm_opinion"] == {"reason": "OK", "is_relevant": True}
    assert [r["model"] for r in requests_sent] == ["gpt-6-luna"] * 2
    assert [r["reasoning"] for r in requests_sent] == [{"effort": "none"}] * 2
    assert "text" in requests_sent[0] and "text" not in requests_sent[1]
    assert "Private" not in caplog.text
    for fallback in (False, True):
        assert (
            f"task=LLMOpinion model=gpt-6-luna fallback={fallback} "
            "input=120 output=10 cached=32 reasoning=0"
        ) in caplog.text


@pytest.mark.asyncio
async def test_default_model_is_luna_without_reasoning(requests_sent):
    await llm.ask_llm("system", "user")

    assert requests_sent[0]["model"] == "gpt-6-luna"
    assert requests_sent[0]["reasoning"] == {"effort": "none"}


@pytest.mark.asyncio
async def test_advanced_model_omits_reasoning(requests_sent):
    await llm.ask_llm("system", "user", model=llm.LLMModel.advanced)

    assert requests_sent[0]["model"] == "gpt-4.1"
    assert "reasoning" not in requests_sent[0]


def test_build_input_for_fallback():
    messages = llm.build_input("  classify  ", "  job  ", Result)

    assert messages == [
        {
            "role": "developer",
            "content": "classify\n\nReturn only valid JSON matching this JSON Schema:\n"
            + json.dumps(Result.model_json_schema()),
        },
        {"role": "user", "content": "job"},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("requests_sent", ["invalid"], indirect=True)
async def test_job_opinion_retries_validation_and_caches_success(requests_sent, caplog):
    caplog.set_level("INFO", logger=llm.logger.name)
    for _ in range(2):
        item = await llm_opinion.process(
            {"title": "Private title", "description_text": "Private description"}
        )
        assert item["llm_opinion"] == {"reason": "OK", "is_relevant": True}

    assert len(requests_sent) == 2
    assert requests_sent[0] == requests_sent[1]
    assert (
        "LLM retry task=LLMOpinion model=gpt-6-luna attempt=2 error=LLMResponseError"
        in caplog.messages
    )
    assert "Private" not in caplog.text


def test_describe_usage_missing():
    assert (
        llm.describe_usage(create_response(), None)
        == "LLM task=text model=gpt-4.1 fallback=False usage=unavailable"
    )


@pytest.mark.asyncio
async def test_cached_job_opinion_distinguishes_model_and_effort(requests_sent, caplog):
    caplog.set_level("INFO", logger=llm.logger.name)
    schema = llm_opinion.LLMOpinion
    await llm.ask_llm("classify", "job", schema=schema)
    await llm.ask_llm("classify", "job", schema=schema, model=llm.LLMModel.advanced)
    await llm.ask_llm("classify", "job", schema=schema, reasoning_effort="low")
    await llm.ask_llm(
        "classify",
        "job",
        schema=schema,
        model=llm.LLMModel.simple,
        reasoning_effort="none",
    )

    assert [(r["model"], r.get("reasoning")) for r in requests_sent] == [
        ("gpt-6-luna", {"effort": "none"}),
        ("gpt-4.1", None),
        ("gpt-6-luna", {"effort": "low"}),
    ]
    assert caplog.text.count("task=LLMOpinion model=gpt-6-luna fallback=False") == 2
