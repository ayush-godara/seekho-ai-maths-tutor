import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.vision_service import (
    VisionServiceError,
    _classify_api_error,
    extract_and_diagnose_with_gemini,
    parse_vision_response,
)


def test_parse_valid_json():
    raw = json.dumps(
        {
            "question": "Solve 2(x + 3) = 14",
            "topic": "Linear Equations",
            "steps": ["2(x + 3) = 14", "2x + 3 = 14"],
            "ai_first_incorrect_step": 2,
            "ai_error_category": "Incorrect distribution",
        }
    )
    out = parse_vision_response(raw)
    assert out.question == "Solve 2(x + 3) = 14"
    assert out.steps == ["2(x + 3) = 14", "2x + 3 = 14"]
    assert out.ai_first_incorrect_step == 2


def test_parse_markdown_fenced_json_and_extra_trailing_data():
    raw = (
        "Here is the diagnosis:\n"
        "```json\n"
        "{\n"
        '  "question": "Solve x + 5 = 9",\n'
        '  "steps": ["x + 5 = 9", "x = 4"],\n'
        '  "ai_first_incorrect_step": null\n'
        "}\n"
        "```\n"
        '{"extra_object_that_caused_extra_data": true}\n'
        "Hope that helps!"
    )
    out = parse_vision_response(raw)
    assert out.question == "Solve x + 5 = 9"
    assert out.steps == ["x + 5 = 9", "x = 4"]
    assert out.ai_first_incorrect_step is None


def test_parse_missing_optional_fields_and_alternate_types():
    raw = json.dumps(
        {
            "question": "Solve 3x = 12",
            "topic": None,
            "steps": [
                {"step_number": 1, "student_work": "3x = 12"},
                {"step_number": 2, "student_work": "x = 4"},
            ],
            "first_error_step": "null",
            "thinking_confidence": "high",
            "hints": ["First nudge", "Second clue"],
            "ai_visual_breakdown": None,
        }
    )
    out = parse_vision_response(raw)
    assert out.topic == "Class 10 Mathematics"
    assert out.steps == ["3x = 12", "x = 4"]
    assert out.ai_first_incorrect_step is None
    assert out.thinking_confidence == "High confidence"
    assert out.hint_level_1 == "First nudge"
    assert out.hint_level_2 == "Second clue"
    assert out.ai_visual_breakdown == []


def test_parse_empty_or_malformed_json_raises():
    with pytest.raises(ValueError):
        parse_vision_response("   ")
    with pytest.raises(ValueError):
        parse_vision_response("This is not JSON at all.")
    with pytest.raises(json.JSONDecodeError):
        parse_vision_response("{broken: json, missing quotes")


def test_error_classification_distinguishes_503_from_network_and_auth():
    class FakeErr(Exception):
        def __init__(self, code, msg):
            super().__init__(msg)
            self.code = code

    cat_503, msg_503 = _classify_api_error(FakeErr(503, "UNAVAILABLE high demand"))
    assert cat_503 == "server_busy"
    assert "high demand" in msg_503.lower()
    assert "network" not in msg_503.lower()

    cat_auth, _ = _classify_api_error(FakeErr(401, "API_KEY invalid"))
    assert cat_auth == "auth"

    cat_net, msg_net = _classify_api_error(TimeoutError("Read timed out"))
    assert cat_net == "network"
    assert "timed out" in msg_net.lower()


def test_controlled_repair_pass_recovers_malformed_response(monkeypatch):
    from google import genai
    from app.config import get_settings
    import os

    os.environ["GEMINI_API_KEY"] = "test-placeholder-key"
    get_settings.cache_clear()

    calls = {"count": 0}

    class _FakeResponse:
        def __init__(self, text):
            self.text = text

    class _FakeModels:
        def generate_content(self, **_kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                # Malformed JSON on first attempt
                return _FakeResponse('{"question": "Solve 2x = 6", "steps": ["2x = 6", ')
            # Valid repaired JSON on repair attempt
            return _FakeResponse(
                json.dumps(
                    {
                        "question": "Solve 2x = 6",
                        "steps": ["2x = 6", "x = 3"],
                        "ai_first_incorrect_step": None,
                    }
                )
            )

    class _FakeClient:
        def __init__(self, **_kwargs):
            self.models = _FakeModels()

    monkeypatch.setattr(genai, "Client", _FakeClient)

    try:
        out = extract_and_diagnose_with_gemini(
            question_image=None,
            attempt_image=None,
            question_text="Solve 2x = 6",
            manual_attempt_steps=["2x = 6", "x = 3"],
            student_explanation=None,
        )
        assert calls["count"] == 2
        assert out.question == "Solve 2x = 6"
        assert out.steps == ["2x = 6", "x = 3"]
    finally:
        os.environ["GEMINI_API_KEY"] = ""
        get_settings.cache_clear()
