import asyncio
import json
import os
import re
from datetime import timedelta
from enum import StrEnum
from textwrap import dedent
from typing import overload
from weakref import WeakKeyDictionary

import tiktoken
from openai import AsyncOpenAI, InternalServerError, RateLimitError, omit
from openai.types.responses import Response
from openai.types.shared import ReasoningEffort
from pydantic import BaseModel, ValidationError
from tenacity import (
    RetryCallState,
    retry_if_exception,
    retry_if_exception_type,
    stop_after_attempt,
    wait_none,
    wait_random_exponential,
)

from jg.coop.lib import loggers
from jg.coop.lib.async_utils import limit
from jg.coop.lib.cache import cache
from jg.coop.lib.mutations import mutates
from jg.coop.lib.retrying import retry


OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


logger = loggers.from_path(__file__)


class LLMModel(StrEnum):
    simple = "gpt-6-luna"
    advanced = "gpt-4.1"


_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, AsyncOpenAI] = (
    WeakKeyDictionary()
)


def get_client() -> AsyncOpenAI:
    # The client's connection pool is bound to the event loop it was used in.
    # Sync commands each run in their own loop within one process, so reusing
    # a client across loops fails with "Event loop is closed".
    loop = asyncio.get_running_loop()
    if loop not in _clients:
        logger.debug("Creating OpenAI client")
        _clients[loop] = AsyncOpenAI(api_key=OPENAI_API_KEY)
    return _clients[loop]


@overload
async def ask_llm(
    system_prompt: str,
    user_prompt: str,
    model: LLMModel = LLMModel.simple,
    schema: None = None,
    *,
    reasoning_effort: ReasoningEffort = None,
) -> str: ...


@overload
async def ask_llm[Schema: BaseModel](
    system_prompt: str,
    user_prompt: str,
    model: LLMModel = LLMModel.simple,
    schema: type[Schema] = ...,
    *,
    reasoning_effort: ReasoningEffort = None,
) -> Schema: ...


@mutates("openai", raises=True)
async def ask_llm[Schema: BaseModel](
    system_prompt: str,
    user_prompt: str,
    model: LLMModel = LLMModel.simple,
    schema: type[Schema] | None = None,
    *,
    reasoning_effort: ReasoningEffort = None,
) -> Schema | str:
    # Resolve defaults before diskcache builds its key from the supplied arguments.
    if model == LLMModel.simple and reasoning_effort is None:
        reasoning_effort = "none"
    return await _ask_llm(
        system_prompt,
        user_prompt,
        model=model,
        schema=schema,
        reasoning_effort=reasoning_effort,
    )


VALIDATION_ATTEMPTS = 3


class LLMResponseError(Exception):
    pass


def is_requests_rate_limit_error(exception: RateLimitError) -> bool:
    return exception.type == "requests" and "requests per day" not in exception.message


def is_tokens_rate_limit_error(exception: RateLimitError) -> bool:
    return exception.type == "tokens"


def log_and_reraise_validation_error(retry_state: RetryCallState) -> None:
    # Runs only after the last validation attempt, so the terminal diagnostic
    # is logged at error level before the exception propagates.
    exception = retry_state.outcome.exception()
    logger.error(str(exception))
    raise exception


def log_retry(state: RetryCallState) -> None:
    schema = state.kwargs["schema"]
    logger.info(
        "LLM retry task=%s model=%s attempt=%s error=%s",
        schema.__name__ if schema else "text",
        state.kwargs["model"],
        state.attempt_number + 1,
        type(state.outcome.exception()).__name__,
    )


@retry(
    retry=(
        retry_if_exception_type(RateLimitError)
        & retry_if_exception(is_requests_rate_limit_error)
    ),
    wait=wait_random_exponential(min=1, max=60),
    stop=stop_after_attempt(5),
    before_sleep=log_retry,
)
@retry(
    retry=(
        retry_if_exception_type(RateLimitError)
        & retry_if_exception(is_tokens_rate_limit_error)
    ),
    wait=wait_random_exponential(min=60, max=5 * 60),
    stop=stop_after_attempt(5),
    before_sleep=log_retry,
)
@retry(
    retry=retry_if_exception_type(InternalServerError),
    wait=wait_random_exponential(min=60, max=5 * 60),
    stop=stop_after_attempt(5),
    before_sleep=log_retry,
)
@retry(
    retry=retry_if_exception_type(LLMResponseError),
    stop=stop_after_attempt(VALIDATION_ATTEMPTS),
    # A bad response is deterministic, so re-ask immediately instead of backing off.
    wait=wait_none(),
    before_sleep=log_retry,
    retry_error_callback=log_and_reraise_validation_error,
)
@cache(expire=timedelta(days=60), tag="llm")
async def _ask_llm[Schema: BaseModel](
    system_prompt: str,
    user_prompt: str,
    *,
    model: LLMModel,
    schema: type[Schema] | None,
    reasoning_effort: ReasoningEffort,
) -> Schema | str:
    reasoning = {"effort": reasoning_effort} if reasoning_effort is not None else omit
    client = get_client()
    async with limit(4):
        logger.debug(
            f"Prompt lengths: {count_tokens(system_prompt)}"
            f" + {count_tokens(user_prompt)} tokens"
        )
        llm_input = build_input(system_prompt, user_prompt)
        if schema:
            # Go through with_raw_response so that, when the SDK fails to parse
            # the structured output, we still have the raw response to inspect
            # (status, refusal, incomplete_details) instead of just an opaque
            # "invalid JSON: EOF" error. The happy path still uses the SDK's own
            # parsing (raw_response.parse()), so we don't reimplement it.
            raw_response = await client.responses.with_raw_response.parse(
                model=str(model),
                reasoning=reasoning,
                input=llm_input,
                text_format=schema,
            )
            try:
                parsed = raw_response.parse()
            except ValidationError as validation_error:
                try:
                    response = Response.model_validate_json(raw_response.text)
                except Exception as diagnostic_error:
                    raise LLMResponseError(
                        "LLM response failed schema validation; could not describe "
                        f"response: {diagnostic_error}"
                    ) from validation_error
                logger.info(describe_usage(response, schema))
                if is_empty_incomplete_response(response):
                    # OpenAI Structured Outputs occasionally returns an empty
                    # incomplete response for large inputs. Plain text generation
                    # works for the same prompt, so fall back and validate locally.
                    logger.warning(
                        "Structured output failed, retrying as plain text: "
                        f"{describe_response(response)}"
                    )
                    fallback_input = build_input(system_prompt, user_prompt, schema)
                    response = await client.responses.create(
                        model=str(model), reasoning=reasoning, input=fallback_input
                    )
                    logger.info(describe_usage(response, schema, fallback=True))
                    try:
                        return parse_llm_json(response.output_text, schema)
                    except ValidationError as fallback_validation_error:
                        raise LLMResponseError(
                            "Plain-text fallback failed schema validation: "
                            f"{describe_response(response)}"
                        ) from fallback_validation_error
                raise LLMResponseError(
                    "LLM response failed schema validation: "
                    f"{describe_response(response)}"
                ) from validation_error
            logger.info(describe_usage(parsed, schema))
            return parsed.output_parsed
        response = await client.responses.create(
            model=str(model), reasoning=reasoning, input=llm_input
        )
        logger.info(describe_usage(response, schema))
        return response.output_text


def build_input(
    system_prompt: str, user_prompt: str, fallback_schema: type[BaseModel] | None = None
) -> list[dict[str, str]]:
    instructions = prompt(system_prompt)
    if fallback_schema:
        instructions += (
            "\n\nReturn only valid JSON matching this JSON Schema:\n"
            f"{json.dumps(fallback_schema.model_json_schema())}"
        )
    return [
        {"role": "developer", "content": instructions},
        {"role": "user", "content": prompt(user_prompt)},
    ]


def describe_usage(
    response: Response, schema: type[BaseModel] | None, *, fallback: bool = False
) -> str:
    task = schema.__name__ if schema else "text"
    prefix = f"LLM task={task} model={response.model} fallback={fallback}"
    if response.usage is None:
        return f"{prefix} usage=unavailable"
    usage = response.usage
    return (
        f"{prefix} input={usage.input_tokens} output={usage.output_tokens}"
        f" cached={usage.input_tokens_details.cached_tokens}"
        f" reasoning={usage.output_tokens_details.reasoning_tokens}"
        f" cache_write={usage.input_tokens_details.cache_write_tokens}"
    )


def parse_llm_json[Schema: BaseModel](text: str, schema: type[Schema]) -> Schema:
    fenced_json_match = re.search(r"```[a-zA-Z]*\s*(.*?)\s*```", text, re.DOTALL)
    if fenced_json_match:
        text = fenced_json_match.group(1)
    return schema.model_validate_json(text)


def is_empty_incomplete_response(response: Response) -> bool:
    return (
        response.status == "incomplete"
        and response.incomplete_details is not None
        and response.incomplete_details.reason == "max_output_tokens"
        and not response.output_text
    )


def describe_response(response: Response) -> str:
    parts = [f"status={response.status!r}"]
    if response.incomplete_details:
        parts.append(f"incomplete_reason={response.incomplete_details.reason!r}")
    if response.error:
        parts.append(f"error={response.error.code!r}: {response.error.message!r}")
    for item in response.output:
        if item.type == "message":
            for content in item.content:
                if content.type == "refusal":
                    parts.append(f"refusal={content.refusal!r}")
    text = response.output_text
    parts.append(f"output_text={text[:500]!r} ({len(text)} chars)")
    return ", ".join(parts)


def count_tokens(text: str) -> int:
    # https://github.com/openai/tiktoken/issues/395#issuecomment-2835806009
    encoding = tiktoken.get_encoding("o200k_base")
    tokens = encoding.encode(text)
    return len(tokens)


def prompt(text: str) -> str:
    return dedent(text).strip()
