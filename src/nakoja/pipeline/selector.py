"""Article pair selector pipeline to identify direct Korea-Japan topical counterparts."""

from typing import List, Tuple, Optional
from openai import OpenAI
from ..config import DEFAULT_MODEL, DEFAULT_TEMPERATURE
from ..schemas import PairSelectionResult
from .retry import parse_structured


SYSTEM_PROMPT = """You are a senior diplomatic and media intelligence analyst specializing in Northeast Asia.
You are given a list of news headlines under a shared broad category.
Your goal is to identify ONE Korean article and ONE Japanese article that discuss the exact same specific event, summit, policy conflict, or figure, making them an ideal pair for balanced comparative analysis."""


def select_article_pair(
    korean_titles: List[str],
    japanese_titles: List[str],
    client: OpenAI,
    model: str = DEFAULT_MODEL,
) -> Tuple[Optional[int], Optional[int], Optional[PairSelectionResult]]:
    """
    Selects the most closely aligned (Korean article index, Japanese article index).
    Returns 0-based indices and the full PairSelectionResult metadata.
    """
    if not korean_titles or not japanese_titles:
        return None, None, None

    prompt_lines = ["--- [KOREAN ARTICLES] ---"]
    for idx, title in enumerate(korean_titles):
        prompt_lines.append(f"K{idx + 1}. {title}")

    prompt_lines.append("\n--- [JAPANESE ARTICLES] ---")
    for idx, title in enumerate(japanese_titles):
        prompt_lines.append(f"J{idx + 1}. {title}")

    prompt_lines.append(
        "\nSelect the best matching pair discussing the exact same issue. "
        "korean_index must be the integer number after 'K', and japanese_index must be the integer number after 'J'."
    )

    user_prompt = "\n".join(prompt_lines)

    def in_range(result: PairSelectionResult) -> Optional[str]:
        """Reject indices the model invented: clamping them to the first pair
        would show this answer's reasoning for a pair it did not choose."""
        k = result.korean_index - 1
        j = result.japanese_index - 1
        if 0 <= k < len(korean_titles) and 0 <= j < len(japanese_titles):
            return None
        return (
            f"범위 밖의 기사 번호 (K{result.korean_index}/{len(korean_titles)}, "
            f"J{result.japanese_index}/{len(japanese_titles)})"
        )

    result = parse_structured(
        client,
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_format=PairSelectionResult,
        temperature=DEFAULT_TEMPERATURE,
        what="한일 기사 페어 선정",
        validate=in_range,
    )

    # Convert 1-based index to 0-based
    return result.korean_index - 1, result.japanese_index - 1, result
