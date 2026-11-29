<!-- Source: README_KR.md (Korean is the source; English and Japanese are translations) · synced 2026-11-27 -->

# Neutralize4KRJP — neutral articles from Korean and Japanese coverage

[English](README.md) · [한국어](README_KR.md) · [日本語](README_JP.md)

[![tests](https://github.com/fairyofdata/Neutralize4KRJP/actions/workflows/tests.yml/badge.svg)](https://github.com/fairyofdata/Neutralize4KRJP/actions/workflows/tests.yml)

> *[瓊瑤世界 (경요세계)](https://www.seoul.co.kr/news/editOpinion/world-stories/2024/07/12/20240712035005): "Two Jade Orbs Reflecting Each Other"*  
> — Inscription by astronomer [Park An-Gi](https://encykorea.aks.ac.kr/Article/E0020900) at Seikenji Temple, Shizuoka, 1643  
>
> *[誠信交隣 (성신교린)](https://www.donga.com/news/People/article/all/20210416/106434451/1): "Exchange with Sincerity and Mutual Trust"*  
> — Written by [Amenomori Hōshū](https://busan.grandculture.net/Contents?local=busan&dataType=01&contents_id=GC04203537) in *Kōrin Teisei*, 1728

A pipeline that pairs JoongAng Ilbo and Yomiuri Shimbun articles on the same issue and has an LLM write a **neutral article in Korean and Japanese** that separates shared facts from each side's emphasis.

*Individual project (Oct–Nov 2024), building on the SW021 "ChatGPT for Business" program at Sungshin Women's University. The repository was formerly `LLM_NAKOJA` (app name LLM-NAKOJA).*

![Step 5 — perspective contrast matrix and the neutral article in Korean and Japanese](./docs/images/step5-neutral-article.png)

<details>
<summary>Earlier steps — step 3 pair matching, step 4 intermediate English summaries</summary>

![Step 3 — matching a Korean and a Japanese article on the same event](./docs/images/step3-pair-matching.png)

![Step 4 — intermediate English summaries](./docs/images/step4-english-summary.png)

</details>

<details>
<summary>Older screen — the first 2024 version, before the restructure</summary>

![Dashboard of the older version](./NAKOJA_Preview.png)

</details>

## Motivation

Diplomatic, historical and economic issues between Korea and Japan are often reported in conflicting ways, shaped by each country's media framing.

> *"If a language model reads and cross-analyzes both countries' coverage, can it write an article that leans toward neither side?"*

Answering that needs a way to measure neutrality, and this repository has not reached that point yet. What it did instead was close off the places where the result could turn into a falsehood — and that is how it came to see where a tool aimed at neutrality distorts things on its own (see [Accuracy and limitations](#accuracy-and-limitations)).

## Design decisions

### 1. Go through English as an intermediate language
Korean and Japanese originals carry national sentiment and implicit framing in their word choice and tone. So the articles are not synthesized directly: each is first **summarized in English, with facts and positions separated**, and the synthesis works from those summaries.
This is a **design intent** to strip first-language framing; whether it actually reduces bias has not been measured. What did turn up is a case where this very step let the model's own distortion in (see [Accuracy and limitations](#accuracy-and-limitations)).

### 2. Take output through Pydantic schemas
Instead of splitting on newlines or regexes, the pipeline uses OpenAI's `beta.chat.completions.parse` with **Pydantic v2** schemas. There is no hand-written parsing, and the comparison (shared facts / Korean emphasis / Japanese emphasis / framing divergence) arrives as typed data. An answer that does not fit the schema becomes a retry and then an error instead of passing quietly. The whole pipeline was run against the live API (`gpt-4o-mini`) on 2026-11-29; the failure rate itself was never measured over a sample.

### 3. Keep the UI apart from the logic
- `src/nakoja/crawler/`: Selenium (headless Chrome) scrapers
- `src/nakoja/pipeline/`: LLM pipeline with no Streamlit dependency (classify → pair → English summary → synthesis)
- `src/nakoja/schemas.py`: output schemas
- `src/nakoja/ui/`: Streamlit UI
- `tests/`: unit tests with a mocked OpenAI client

## Pipeline

```
[JoongAng Ilbo scraper]             [Yomiuri Shimbun scraper]
          ↓                                     ↓
    Korean articles                       Japanese articles
          ↘                                     ↙
            [Combined dataset / sample data in data/]
                                ↓
                 [1. Topic classifier (GPT)]
              Diplomacy / Security / Economy / etc.
                                ↓
               [2. Pair selector (structured output)]
              Articles on the same summit or issue
                                ↓
             [3. Intermediate English summaries]
             Korean summary        Japanese summary
             (instructed to drop L1 framing)
                                ↓
          [4. Comparison & neutral article synthesis]
           - Shared facts
           - Contrasting emphases (KR vs JP)
           - Framing divergence
           - 🇰🇷 Korean neutral article
           - 🇯🇵 Japanese neutral article
```

## Tech stack

- Python 3.10+, OpenAI API (`gpt-4o-mini` by default, set `OPENAI_MODEL` in `.env` to change), Pydantic v2
- Selenium (headless Chrome), BeautifulSoup4, Streamlit
- pytest, pytest-mock, `pyproject.toml` (PEP 621)

## Quick start

```bash
git clone https://github.com/fairyofdata/Neutralize4KRJP.git
cd Neutralize4KRJP
pip install -r requirements.txt
```

Create a `.env` file in the project root:
```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

```bash
streamlit run main.py
```
Open `http://localhost:8501`. The **[샘플 데이터셋 즉시 로드]** (load sample dataset) button runs the whole pipeline on the articles in `data/` without scraping. Classification, pairing, summarizing and synthesis call the API, so a key is still needed.

## Tests

```bash
pytest
```
- 25 unit tests (as run on 2026-11-29). With a mocked OpenAI client they check **schema serialization and pipeline branches**, including that a failed step raises instead of returning a fabricated result, and that retries happen. No API key, no network, no cost.
- They do not measure the quality of the LLM output (factual accuracy, neutrality), nor how the live API behaves — the whole pipeline was run once against `gpt-4o-mini` on 2026-11-29, and that is all (see [Accuracy and limitations](#accuracy-and-limitations)).
- GitHub Actions runs the same tests on every push (tests only, no deployment).

## Data

The four CSV files in `data/` are articles collected from the JoongAng Ilbo and Yomiuri Shimbun websites on 2024-11-23 (23 JoongAng articles; 25 Yomiuri articles, 13 of them with body text). They are a small sample for the demo and the tests. Copyright of the articles belongs to each publisher; do not redistribute them or use them for other purposes.

## Accuracy and limitations

In a pipeline that aims at neutrality, a wrong output is not merely wrong — it is **distortion wearing the face of neutrality**. So the places where the result could turn into a falsehood were closed off first.

- **A failed step never returns a fabricated result.** The summarizer and synthesizer used to swallow exceptions and return placeholder text, which the screen then presented as a finished neutral article. Now a step retries up to three times and otherwise stops with an error ([ADR 0003](docs/adr/0003-no-fabricated-fallbacks.md) · [0004](docs/adr/0004-retry-before-giving-up.md)).
- **Articles without a body are kept out of the candidate list.** The sample holds rows where only the headline was collected; left in, the model would summarize an article it never read. The number dropped is printed on screen.
- **Output comes back through schemas.** With no hand-written parsing, a malformed answer cannot pass quietly — it becomes a retry or an error.

### The distortion came from the model, not from politics

The step 4 and 5 screenshots above show it. The Japanese source says `石破首相` (Shigeru Ishiba, in office since October 2024), yet the intermediate English summary names his predecessor, **Fumio Kishida**. Both runs on 2026-11-29 (`gpt-4o-mini`) slipped at the same point; the final article says Ishiba, but the contrast matrix keeps the wrong name.

What this project set out to guard against was **press framing and political stance**. The distortion that actually reached the article came from somewhere else. The predecessor, in office for about three years, is abundant in the training data; the newly appointed successor is not. The model followed that distribution rather than the source in front of it (an inference from what was observed). The intermediate step built to strip human bias introduced the model's own distributional bias instead.

The gap in time made this clearer. The sample is from November 2024; the run is from November 2026, exactly two years later. The data had moved on in between, and the same name was still wrong at the same point. The pull toward the long-serving figure over the newly appointed one did not fade with time. Without picking the project back up two years later, there would have been no way to see that.

So **the output of a tool built for neutrality is no exception to critical scrutiny either.** Treating bias and distortion as questions for journalism and politics alone means missing the same distortion when it arrives from the technical side. That, rather than the quality of any synthesized article, is the clearest finding in this repository.

### Not verified

- **Neutrality itself is not measured.** There is no human evaluation or reference data on whether the English step reduces bias or whether the synthesized article is balanced. The output is "designed to aim for neutrality".
- No code catches a slip like the one above. There is still no check comparing names and dates against the source.
- The full pipeline was run against the live API on 2026-11-29 (`gpt-4o-mini`), but the parse failure rate was never measured over a sample.
- Two publishers, one day's sample. The choice of publishers itself shapes the result.
- The scrapers follow the sites' structure as of November 2024 and may break when the sites change.

## Author

**Jiheon Baek (백지헌)** · Software engineer (Okayama, Japan)  
GitHub [@fairyofdata](https://github.com/fairyofdata) · LinkedIn [in/hjbaek](https://www.linkedin.com/in/hjbaek/)

## License

MIT — see [LICENSE](LICENSE). The article text in `data/` is not covered by this license.
