import io
import os
import sys
from pathlib import Path

from PIL import Image
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.database.db import init_db
from app.main import app


def _setup_temp_db(tmp_path: Path):
    db_file = tmp_path / "test_thinkback.db"
    os.environ["DATABASE_PATH"] = str(db_file)
    os.environ["GEMINI_API_KEY"] = ""
    get_settings.cache_clear()
    init_db(str(db_file))


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (120, 80), color=(245, 245, 245))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_demo_scenarios(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["demo_mode_ready"] is True

        scenarios = client.get("/api/demo/scenarios")
        assert scenarios.status_code == 200
        items = scenarios.json()
        assert len(items) >= 8
        topics = {item["topic"] for item in items}
        assert {
            "Linear Equations",
            "Quadratic Equations",
            "Polynomials",
            "Arithmetic Progression",
            "Triangles",
            "Coordinate Geometry",
            "Trigonometry",
            "Statistics",
        }.issubset(topics)


def test_manual_sympy_analysis_and_history_persistence(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        res = client.post(
            "/api/analyze",
            data={
                "question_text": "Solve: 2(x + 3) = 14",
                "attempt_steps": "2(x + 3) = 14\n2x + 3 = 14\n2x = 11\nx = 5.5",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["mode"] == "manual_sympy"
        assert body["sympy_verified"] is True
        assert body["first_incorrect_step"] == 2
        session_id = body["session_id"]

        # Quick learner responds and retries step
        r_resp = client.post(
            "/api/tutor/respond",
            json={
                "session_id": session_id,
                "student_message": "I forgot to multiply 2 by 3, it should be 2x + 6 = 14",
            },
        )
        assert r_resp.status_code == 200
        assert r_resp.json()["prompt_for_reattempt"] is True

        r_retry = client.post(
            "/api/tutor/reattempt",
            json={"session_id": session_id, "corrected_step": "2x + 6 = 14"},
        )
        assert r_retry.status_code == 200
        assert r_retry.json()["mistake_resolved"] is True

        r_refl = client.post(
            "/api/tutor/reflect",
            json={
                "session_id": session_id,
                "reflection": "Distribute the outside factor to every term in brackets.",
            },
        )
        assert r_refl.status_code == 200
        assert r_refl.json()["learner_state"]["reflection_completed"] is True

        # Check history & weakness tracker
        hist = client.get("/api/sessions")
        assert hist.status_code == 200
        h_body = hist.json()
        assert h_body["total_sessions"] == 1
        assert h_body["resolved_sessions"] == 1
        assert h_body["weakness_tracker"][0]["error_category"] == "Incorrect distribution"


def test_invalid_image_rejected_and_missing_key_honesty(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        # Invalid/corrupted file upload -> 400
        bad = client.post(
            "/api/analyze",
            files={"attempt_image": ("broken.png", b"not-a-real-image", "image/png")},
            data={"question_text": "Solve: 2(x + 3) = 14"},
        )
        assert bad.status_code == 400

        # Valid image upload without GEMINI_API_KEY and without manual steps -> 422 honest refusal
        no_key = client.post(
            "/api/analyze",
            files={"attempt_image": ("attempt.png", _make_png_bytes(), "image/png")},
            data={"question_text": "Solve: 2(x + 3) = 14"},
        )
        assert no_key.status_code == 422
        assert "GEMINI_API_KEY" in no_key.json()["detail"]


def test_struggling_learner_demo_end_to_end(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        start = client.post(
            "/api/demo/start",
            json={"scenario_id": "linear_distributive", "persona": "struggling_learner"},
        )
        assert start.status_code == 200
        sid = start.json()["id"]

        t1 = client.post(
            "/api/tutor/respond",
            json={"session_id": sid, "student_message": "I don't understand why 3 changes."},
        )
        assert t1.status_code == 200
        assert t1.json()["adapted_due_to_confusion"] is True
        assert t1.json()["hint_level_used"] == 2

        t2 = client.post(
            "/api/tutor/respond",
            json={"session_id": sid, "student_message": "Still confused, explain simpler."},
        )
        assert t2.status_code == 200
        assert t2.json()["hint_level_used"] == 3
        assert t2.json()["strategy_used"] == "simpler_example"

        detail = client.get(f"/api/sessions/{sid}")
        assert detail.status_code == 200
        assert len(detail.json()["interactions"]) >= 5


def test_image_upload_and_confirm_steps_workflow(tmp_path):
    _setup_temp_db(tmp_path)
    png_bytes = _make_png_bytes()
    with TestClient(app) as client:
        upload_res = client.post(
            "/api/analyze",
            files={
                "question_image": ("question.png", png_bytes, "image/png"),
                "attempt_image": ("attempt.png", png_bytes, "image/png"),
            },
            data={
                "question_text": "Solve: 2(x + 3) = 14",
                "attempt_steps": "2(x + 3) = 14\n2x + 3 = 14\n2x = 11\nx = 5.5",
            },
        )
        assert upload_res.status_code == 200
        body = upload_res.json()
        assert body["mode"] == "manual_sympy"
        assert body["first_incorrect_step"] == 2
        assert body["question_image_preview"].startswith("data:image/jpeg;base64,")
        assert body["attempt_image_preview"].startswith("data:image/jpeg;base64,")

        sid = body["session_id"]

        confirm_res = client.post(
            "/api/analyze/confirm-steps",
            json={
                "session_id": sid,
                "question": "Solve: 2(x + 3) = 14",
                "steps": ["2(x + 3) = 14", "2x + 6 = 14", "2x = 8", "x = 4"],
            },
        )
        assert confirm_res.status_code == 200
        updated = confirm_res.json()
        assert updated["analysis"]["mode"] == "manual_sympy"
        assert updated["analysis"]["all_steps_correct"] is True
        assert updated["analysis"]["first_incorrect_step"] is None
        assert updated["analysis"]["question_image_preview"].startswith("data:image/jpeg;base64,")
        assert updated["analysis"]["attempt_image_preview"].startswith("data:image/jpeg;base64,")


def test_confirm_steps_live_ai_geometry_and_sanitized_sdk_errors(tmp_path, monkeypatch):
    from google import genai
    from app.services import diagnosis_service
    from app.services.vision_service import VisionExtractionOutput

    _setup_temp_db(tmp_path)
    os.environ["GEMINI_API_KEY"] = "test-placeholder-key-for-mock"
    get_settings.cache_clear()

    def _mock_gemini_geometry(**_kwargs):
        return VisionExtractionOutput(
            question="In triangle ABC, DE || BC. AD=3, DB=6, AE=4. Find AC.",
            topic="Triangles",
            steps=["AD / DB = AE / EC", "3 / 6 = 4 / EC", "EC = 8", "AC = 8"],
            thinking_confidence="High confidence",
            ai_first_incorrect_step=4,
            ai_error_category="Missing operation",
            ai_exact_error="Set AC = EC instead of AE + EC.",
            ai_why_incorrect="E divides AC into AE and EC.",
            ai_underlying_concept="Basic Proportionality Theorem",
            ai_expected_step="AC = AE + EC = 4 + 8 = 12",
            ai_initial_teacher_message="Check whether the question asked for EC or AC.",
        )

    monkeypatch.setattr(
        diagnosis_service,
        "extract_and_diagnose_with_gemini",
        lambda **kw: _mock_gemini_geometry(**kw),
    )

    with TestClient(app) as client:
        png_bytes = _make_png_bytes()
        init_res = client.post(
            "/api/analyze",
            files={"attempt_image": ("geo.png", png_bytes, "image/png")},
            data={"question_text": "In triangle ABC, DE || BC. AD=3, DB=6, AE=4. Find AC."},
        )
        assert init_res.status_code == 200
        assert init_res.json()["mode"] == "live_ai"
        sid = init_res.json()["session_id"]

        confirm_res = client.post(
            "/api/analyze/confirm-steps",
            json={
                "session_id": sid,
                "question": "In triangle ABC, DE || BC. AD=3, DB=6, AE=4. Find AC.",
                "steps": ["By BPT AD / DB = AE / EC", "3 / 6 = 4 / EC", "EC = 8 cm", "AC = 8 cm"],
            },
        )
        assert confirm_res.status_code == 200
        assert confirm_res.json()["analysis"]["mode"] == "live_ai"
        assert confirm_res.json()["analysis"]["first_incorrect_step"] == 4

    # Restore real vision call and verify SDK exception details are never leaked to student
    monkeypatch.undo()

    class _FailingModels:
        def generate_content(self, **_kwargs):
            raise RuntimeError("INTERNAL_RAW_SDK_STACK_DETAIL_999 503 unavailable")

    class _FailingClient:
        def __init__(self, **_kwargs):
            self.models = _FailingModels()

    monkeypatch.setattr(genai, "Client", _FailingClient)
    monkeypatch.setattr("app.services.vision_service.time.sleep", lambda _s: None)

    with TestClient(app) as client:
        err_res = client.post(
            "/api/analyze",
            files={"attempt_image": ("geo.png", _make_png_bytes(), "image/png")},
            data={"question_text": "Solve 2(x + 3) = 14"},
        )
        assert err_res.status_code == 422
        detail = err_res.json()["detail"]
        assert "INTERNAL_RAW_SDK_STACK_DETAIL_999" not in detail
        assert "high demand" in detail.lower()

    os.environ["GEMINI_API_KEY"] = ""
    get_settings.cache_clear()


def test_oversized_image_rejected(tmp_path):
    _setup_temp_db(tmp_path)
    # Default MAX_IMAGE_SIZE_MB is 10; send >10 MB payload
    oversized = b"\x89PNG\r\n\x1a\n" + (b"0" * (10 * 1024 * 1024 + 64))
    with TestClient(app) as client:
        res = client.post(
            "/api/analyze",
            files={"attempt_image": ("huge.png", oversized, "image/png")},
            data={"question_text": "Solve: 2(x + 3) = 14"},
        )
        assert res.status_code == 400
        assert "maximum allowed size" in res.json()["detail"].lower()


def test_all_eight_demo_scenarios_start_and_persist(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        scenarios_res = client.get("/api/demo/scenarios")
        assert scenarios_res.status_code == 200
        scenarios = scenarios_res.json()
        assert len(scenarios) == 8

        for sc in scenarios:
            start_res = client.post(
                "/api/demo/start",
                json={"scenario_id": sc["id"]},
            )
            assert start_res.status_code == 200
            detail = start_res.json()
            assert detail["analysis"]["mode"] == "deterministic_demo"
            assert detail["analysis"]["first_incorrect_step"] is not None
            assert detail["analysis"]["mistake_detail"]["error_category"] == sc["error_category"]
            assert len(detail["interactions"]) == 1

        history = client.get("/api/sessions").json()
        assert history["total_sessions"] == 8
