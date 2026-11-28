"""Retrying wrapper around OpenAI Structured Outputs calls.

A step that fails tries again before giving up (docs/adr/0004) and must never
hand back a result the model did not produce (docs/adr/0003). The client already
retries connection errors, 429 and 5xx on its own; this layer covers what it
does not: a refusal, an empty `parsed`, or an answer that fails the caller's own
sanity check.
"""

import time
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

from .errors import PipelineError

T = TypeVar("T")

# Attempts per step, and the base for linear backoff between them.
ATTEMPTS = 3
SLEEP_SECONDS = 1.0


def parse_structured(
    client: Any,
    *,
    model: str,
    messages: List[Dict[str, str]],
    response_format: Type[T],
    temperature: float,
    what: str,
    validate: Optional[Callable[[T], Optional[str]]] = None,
) -> T:
    """Return the parsed structured output, retrying until it is usable.

    `what` names the step in Korean for the error shown to the user.
    `validate` returns None when the answer is usable, or why it is not; an
    unusable answer is retried like a failed call.

    Raises PipelineError once every attempt has failed.
    """
    problem = "원인을 알 수 없습니다."

    for attempt in range(1, ATTEMPTS + 1):
        try:
            completion = client.beta.chat.completions.parse(
                model=model,
                messages=messages,
                response_format=response_format,
                temperature=temperature,
            )
        except Exception as exc:
            problem = f"{type(exc).__name__}: {exc}"
        else:
            parsed = completion.choices[0].message.parsed
            if parsed is None:
                problem = "구조화된 결과가 비어 있습니다(모델이 거부했거나 길이 제한에 걸렸습니다)."
            else:
                invalid = validate(parsed) if validate is not None else None
                if invalid is None:
                    return parsed
                problem = invalid

        if attempt < ATTEMPTS:
            time.sleep(SLEEP_SECONDS * attempt)

    raise PipelineError(f"{what}: {ATTEMPTS}번 시도했지만 실패했습니다 — {problem}")
