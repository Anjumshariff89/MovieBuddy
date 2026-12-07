from types import SimpleNamespace

from src.retrieval.generator import (
    MAX_TOKENS,
    MODEL_NAME,
    SYSTEM_PROMPT,
    TEMPERATURE,
    generate_recommendations,
)


class _MockGroqClient:
    """Mock Groq client returning 1 valid title_id and 1 hallucinated title_id."""

    class _Chat:
        class _Completions:
            @staticmethod
            def create(model, temperature, max_tokens, messages):
                assert model == MODEL_NAME
                assert temperature == TEMPERATURE
                assert max_tokens == MAX_TOKENS
                content = (
                    '{"summary": "Top grounded picks for your vibe.", '
                    '"recommendations": ['
                    '{"title_id": "m_9999999", "why_it_matches": "Hallucinated film."}, '
                    '{"title_id": "m_140915", "why_it_matches": "A light-hearted Hindi comedy about college friends."}'
                    ']}'
                )
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
                )

        completions = _Completions()

    chat = _Chat()


def test_phase5_config_and_system_prompt():
    assert MODEL_NAME == "openai/gpt-oss-20b"
    assert TEMPERATURE == 0.2
    assert MAX_TOKENS == 500
    assert "retrieve()" in SYSTEM_PROMPT
    assert "SPOILER-FREE" in SYSTEM_PROMPT


def test_phase5_matched_scenario_strips_hallucinations():
    res = generate_recommendations(
        "Something light about friendship, Kannada or Hindi, under 2 hours, free to watch.",
        client=_MockGroqClient(),
    )
    assert res["no_match"] is False
    assert 1 <= len(res["recommendations"]) <= 5
    returned_ids = {r["title_id"] for r in res["recommendations"]}
    assert "m_9999999" not in returned_ids


def test_phase5_no_match_scenario():
    res = generate_recommendations(
        "Free French horror series on Netflix under 30 minutes from 1980s.",
        client=_MockGroqClient(),
    )
    assert res["no_match"] is True
    assert res["recommendations"] == []
    assert "No matching titles" in res["summary"]
