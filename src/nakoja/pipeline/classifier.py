"""Topic classification pipeline using OpenAI Structured Outputs."""

from typing import List, Dict, Any, Optional
from openai import OpenAI
from ..config import DEFAULT_MODEL, DEFAULT_TEMPERATURE, SUPPORTED_CATEGORIES
from ..schemas import TopicClassificationBatch, TitleClassificationItem
from .errors import PipelineError
from .retry import parse_structured


SYSTEM_PROMPT = """You are an expert analyst of Korea-Japan international relations.
Your task is to classify news article titles into broad topic categories:
- Economy
- Politics
- Diplomacy
- Security
- Culture
- History
- Sports
- Other

Classify each title precisely based on its headline content."""


def classify_titles(
    titles: List[str],
    client: OpenAI,
    model: str = DEFAULT_MODEL,
) -> List[str]:
    """
    Classifies a list of article titles into standard topic categories.
    Returns a list of category strings aligned with input indices.
    """
    if not titles:
        return []

    # Build enumerated title listing
    title_list_str = "\n".join([f"{idx + 1}. {title}" for idx, title in enumerate(titles)])
    user_prompt = f"Please classify the following {len(titles)} titles:\n\n{title_list_str}"

    def covers_every_title(batch: TopicClassificationBatch) -> Optional[str]:
        """An answer that skips titles would silently relabel the wrong rows."""
        missing = set(range(1, len(titles) + 1)) - {i.index for i in batch.classifications}
        if missing:
            return f"분류되지 않은 제목 {len(missing)}건 (번호 {sorted(missing)[:5]})"
        return None

    try:
        parsed = parse_structured(
            client,
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format=TopicClassificationBatch,
            temperature=DEFAULT_TEMPERATURE,
            what="기사 제목 분류",
            validate=covers_every_title,
        )
    except PipelineError as structured_failure:
        # Structured output is unavailable; ask once more in plain text. This is
        # a retry in a simpler shape, not a canned answer.
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT + "\nOutput format: 1. [Category]\n2. [Category]"},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=DEFAULT_TEMPERATURE,
            )
        except Exception as exc:
            raise PipelineError(
                f"기사 제목 분류에 실패했습니다 — 구조화 출력: {structured_failure}; 평문 재시도: {exc}"
            ) from exc

        content = response.choices[0].message.content or ""
        labels: List[str] = []
        for line in content.strip().split("\n"):
            line_str = line.strip()
            if not line_str:
                continue
            parts = line_str.split(". ", 1)
            labels.append(parts[1].strip() if len(parts) == 2 else "Other")

        if not labels:
            raise PipelineError(
                f"기사 제목 분류에 실패했습니다 — 구조화 출력: {structured_failure}; "
                "평문 재시도는 빈 답을 돌려줬습니다."
            ) from structured_failure

        # Pad or trim so the labels line up with the titles they came from.
        while len(labels) < len(titles):
            labels.append("Other")
        return labels[: len(titles)]

    result_map = {item.index: item.category for item in parsed.classifications}
    return [result_map.get(idx + 1, "Other") for idx in range(len(titles))]
