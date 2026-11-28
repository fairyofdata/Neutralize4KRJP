"""Article pair selector pipeline to identify direct Korea-Japan topical counterparts."""

from typing import List, Tuple, Optional
from openai import OpenAI
from ..config import DEFAULT_MODEL, DEFAULT_TEMPERATURE
from ..schemas import PairSelectionResult
from .errors import PipelineError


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

    try:
        completion = client.beta.chat.completions.parse(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format=PairSelectionResult,
            temperature=DEFAULT_TEMPERATURE,
        )
    except Exception as exc:
        raise PipelineError(f"한일 기사 페어를 고르지 못했습니다: {exc}") from exc

    result = completion.choices[0].message.parsed
    if result is None:
        raise PipelineError(
            "페어 선정 결과가 구조화된 형식으로 돌아오지 않았습니다 "
            "(모델이 거부했거나 출력이 길이 제한에 걸렸습니다)."
        )

    # Convert 1-based index to 0-based
    k_idx = result.korean_index - 1
    j_idx = result.japanese_index - 1

    if not (0 <= k_idx < len(korean_titles) and 0 <= j_idx < len(japanese_titles)):
        # Clamping to the first pair would report this result's reasoning for a
        # pair the model did not choose, so refuse the answer instead.
        raise PipelineError(
            f"모델이 범위 밖의 기사 번호를 돌려줬습니다 "
            f"(K{result.korean_index}/{len(korean_titles)}, J{result.japanese_index}/{len(japanese_titles)})."
        )

    return k_idx, j_idx, result
