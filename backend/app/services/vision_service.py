import json
import logging
import re
import time
from typing import Any, Optional
from pydantic import BaseModel, Field, ValidationError

from app.config import get_settings
from app.services.image_processor import ProcessedImage

logger = logging.getLogger(__name__)

FALLBACK_VISION_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
)
GEMINI_TIMEOUT_MS = 60_000
MAX_TRANSIENT_RETRIES_PER_MODEL = 2


class VisionExtractionOutput(BaseModel):
    question: str = ""
    topic: str = "Class 10 Mathematics"
    steps: list[str] = Field(default_factory=list)
    uncertain_expressions: list[str] = Field(default_factory=list)
    thinking_confidence: str = "High confidence"
    ai_first_incorrect_step: Optional[int] = None
    ai_error_category: str = "None"
    ai_exact_error: str = ""
    ai_why_incorrect: str = ""
    ai_underlying_concept: str = ""
    ai_expected_step: str = ""
    ai_visual_breakdown: list[str] = Field(default_factory=list)
    ai_initial_teacher_message: str = ""
    hint_level_1: str = ""
    hint_level_2: str = ""
    hint_level_3: str = ""
    hint_level_4: str = ""
    hint_level_5: str = ""
    full_worked_solution: list[str] = Field(default_factory=list)


class VisionServiceError(RuntimeError):
    """Raised when live AI vision extraction fails or is unavailable."""


EXTRACTION_SYSTEM_PROMPT = """You are ThinkBack AI, an empathetic Class 10 mathematics teacher in India.
You are examining a student's mathematics question and their handwritten solution attempt.

CRITICAL RULES:
1. NEVER invent or hallucinate unreadable handwritten symbols. If any digit, sign, variable, or line is blurry or ambiguous, list it verbatim in `uncertain_expressions`, mark `thinking_confidence` as "Needs confirmation" or "Uncertain handwriting", and use `[uncertain: ...]` inside the step.
2. Extract ALL of the student's steps faithfully in exact top-to-bottom order — preserve their mistakes! Do NOT silently fix or skip steps during transcription.
3. If every step in the student's attempt is mathematically valid, set `ai_first_incorrect_step` to null and `ai_error_category` to "None". Never invent a mistake in a correct solution.
4. Otherwise, find the FIRST step where their mathematical reasoning goes wrong.
5. Explain like a patient human teacher noticing a specific line in their notebook (e.g., "I noticed something interesting in your second step...").
6. Provide 5 progressive Socratic hints (`hint_level_1` through `hint_level_5`) that guide without immediately giving away the final answer.
7. Return ONLY valid JSON matching the requested schema, with no surrounding markdown or commentary."""


def _strip_markdown_fences(text: str) -> str:
    stripped = text.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    # Remove partial leading/trailing fences if the model emitted only one side
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _extract_first_json_object(text: str) -> dict[str, Any]:
    cleaned = _strip_markdown_fences(text)
    if not cleaned:
        raise ValueError("Empty response text")

    # 1. Direct strict JSON parse
    try:
        loaded = json.loads(cleaned)
        if isinstance(loaded, dict):
            return loaded
    except json.JSONDecodeError:
        pass

    # 2. Safe raw_decode from the first '{' (handles Extra data / trailing commentary / preamble prose)
    start_idx = cleaned.find("{")
    if start_idx == -1:
        raise ValueError("No JSON object found in model output")

    decoder = json.JSONDecoder()
    obj, _end_idx = decoder.raw_decode(cleaned[start_idx:])
    if not isinstance(obj, dict):
        raise ValueError("Top-level JSON value is not an object")
    return obj


def _coerce_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _coerce_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [line.strip() for line in value.splitlines() if line.strip()]
    if not isinstance(value, list):
        return [str(value).strip()] if str(value).strip() else []

    out: list[str] = []
    for item in value:
        if isinstance(item, str):
            if item.strip():
                out.append(item.strip())
        elif isinstance(item, dict):
            expr = (
                item.get("student_work")
                or item.get("expression")
                or item.get("work")
                or item.get("step")
                or item.get("text")
            )
            if expr is not None and str(expr).strip():
                out.append(str(expr).strip())
        elif item is not None:
            s = str(item).strip()
            if s:
                out.append(s)
    return out


def _coerce_optional_int(value: Any) -> Optional[int]:
    if value is None or value == "" or str(value).lower() == "null":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 1 else None
    if isinstance(value, float):
        iv = int(value)
        return iv if iv >= 1 else None
    match = re.search(r"\d+", str(value))
    if match:
        iv = int(match.group(0))
        return iv if iv >= 1 else None
    return None


def _coerce_extraction_dict(raw_dict: dict[str, Any]) -> dict[str, Any]:
    """Normalize alternate key names, missing optional fields, and unexpected types safely."""
    steps = _coerce_str_list(raw_dict.get("steps"))
    uncertain = _coerce_str_list(raw_dict.get("uncertain_expressions"))
    visual = _coerce_str_list(raw_dict.get("ai_visual_breakdown") or raw_dict.get("visual_breakdown"))
    full_sol = _coerce_str_list(raw_dict.get("full_worked_solution"))

    first_err = _coerce_optional_int(
        raw_dict.get("ai_first_incorrect_step")
        if "ai_first_incorrect_step" in raw_dict
        else raw_dict.get("first_error_step")
    )

    hints_list = _coerce_str_list(raw_dict.get("hints"))
    def _hint(idx: int, key: str) -> str:
        val = _coerce_str(raw_dict.get(key))
        if val:
            return val
        return hints_list[idx] if idx < len(hints_list) else ""

    confidence_raw = _coerce_str(raw_dict.get("thinking_confidence"), "High confidence")
    conf_lower = confidence_raw.lower()
    if "uncertain" in conf_lower or uncertain:
        confidence = "Uncertain handwriting"
    elif "confirm" in conf_lower or "medium" in conf_lower or "low" in conf_lower:
        confidence = "Needs confirmation"
    elif "high" in conf_lower:
        confidence = "High confidence"
    else:
        confidence = confidence_raw or "Needs confirmation"

    return {
        "question": _coerce_str(raw_dict.get("question")),
        "topic": _coerce_str(raw_dict.get("topic"), "Class 10 Mathematics") or "Class 10 Mathematics",
        "steps": steps,
        "uncertain_expressions": uncertain,
        "thinking_confidence": confidence,
        "ai_first_incorrect_step": first_err,
        "ai_error_category": _coerce_str(
            raw_dict.get("ai_error_category") or raw_dict.get("error_type"),
            "None",
        )
        or "None",
        "ai_exact_error": _coerce_str(
            raw_dict.get("ai_exact_error") or raw_dict.get("error_explanation")
        ),
        "ai_why_incorrect": _coerce_str(
            raw_dict.get("ai_why_incorrect") or raw_dict.get("error_explanation")
        ),
        "ai_underlying_concept": _coerce_str(raw_dict.get("ai_underlying_concept")),
        "ai_expected_step": _coerce_str(
            raw_dict.get("ai_expected_step") or raw_dict.get("corrected_step")
        ),
        "ai_visual_breakdown": visual,
        "ai_initial_teacher_message": _coerce_str(
            raw_dict.get("ai_initial_teacher_message") or raw_dict.get("overall_feedback")
        ),
        "hint_level_1": _hint(0, "hint_level_1"),
        "hint_level_2": _hint(1, "hint_level_2"),
        "hint_level_3": _hint(2, "hint_level_3"),
        "hint_level_4": _hint(3, "hint_level_4"),
        "hint_level_5": _hint(4, "hint_level_5"),
        "full_worked_solution": full_sol,
    }


def parse_vision_response(raw_text: str) -> VisionExtractionOutput:
    """
    Safely parse and validate Gemini Vision output across strict JSON, markdown-fenced JSON,
    extra trailing/leading prose, missing optional fields, and coercible field types.
    Never invents mathematical steps if none are present.
    """
    if not raw_text or not raw_text.strip():
        raise ValueError("Model returned an empty response.")

    raw_dict = _extract_first_json_object(raw_text)
    normalized = _coerce_extraction_dict(raw_dict)
    validated = VisionExtractionOutput.model_validate(normalized)
    if not validated.question and not validated.steps:
        raise ValueError("Parsed response contained neither a question nor solution steps.")
    return validated


def _classify_api_error(exc: Exception) -> tuple[str, str]:
    """
    Classify Gemini SDK / HTTP errors cleanly into (category, student_safe_message).
    Categories: 'auth', 'rate_limit', 'model_not_found', 'bad_request', 'server_busy', 'network', 'unknown'.
    """
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    err_lower = str(exc).lower()
    exc_name = type(exc).__name__.lower()

    if code in (401, 403) or any(
        tok in err_lower for tok in ("api_key", "api key", "unauthenticated", "permission_denied", "401", "403")
    ):
        return (
            "auth",
            "The configured Gemini API key could not be authenticated. "
            "Please verify the server configuration or use Demo / Manual SymPy mode.",
        )

    if code == 404 or "not_found" in err_lower or "no longer available" in err_lower:
        return (
            "model_not_found",
            "The configured Gemini model is unavailable for this API key. "
            "Please update GEMINI_MODEL in .env or use Demo / Manual SymPy mode.",
        )

    if code == 400 or "invalid_argument" in err_lower:
        return (
            "bad_request",
            "The uploaded image or request format could not be accepted by the AI vision service. "
            "Please try a standard JPEG or PNG photo.",
        )

    if code == 429 or any(tok in err_lower for tok in ("429", "quota", "rate", "resourceexhausted")):
        return (
            "rate_limit",
            "The Gemini AI rate limit was reached. Please wait a moment and try again, "
            "or enter your steps manually.",
        )

    if code in (500, 502, 503, 504) or any(
        tok in err_lower for tok in ("503", "unavailable", "high demand", "overloaded", "internal")
    ):
        return (
            "server_busy",
            "Google's Gemini AI model is temporarily experiencing high demand. "
            "Please try again in a few seconds, or use Demo / Manual SymPy mode.",
        )

    if any(
        tok in err_lower or tok in exc_name
        for tok in ("timeout", "timed out", "connect", "network", "dns", "socket", "remoteprotocol")
    ):
        return (
            "network",
            "Connection to the AI vision service timed out or could not be established. "
            "Please try again or use Demo / Manual SymPy mode.",
        )

    return (
        "unknown",
        "The AI vision service could not process your request right now. "
        "Please try a clearer image, enter your steps manually, or use Demo Mode.",
    )


def _repair_json_with_model(
    client: Any,
    types: Any,
    model_name: str,
    malformed_text: str,
) -> VisionExtractionOutput:
    """Single controlled repair pass preserving the model's original mathematical content."""
    repair_prompt = (
        "Convert the following model output into a single valid JSON object matching the schema. "
        "Preserve all mathematical expressions, steps, and errors exactly as written without inventing new ones.\n\n"
        f"ORIGINAL OUTPUT:\n{malformed_text[:6000]}"
    )
    resp = client.models.generate_content(
        model=model_name,
        contents=[repair_prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=VisionExtractionOutput,
            temperature=0.0,
            max_output_tokens=4096,
        ),
    )
    return parse_vision_response(resp.text or "")


def extract_and_diagnose_with_gemini(
    question_image: Optional[ProcessedImage],
    attempt_image: Optional[ProcessedImage],
    question_text: Optional[str],
    manual_attempt_steps: Optional[list[str]],
    student_explanation: Optional[str],
) -> VisionExtractionOutput:
    settings = get_settings()
    if not settings.ai_configured:
        raise VisionServiceError("GEMINI_API_KEY is not configured.")

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise VisionServiceError("google-genai package is not installed.") from exc

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_MS),
    )

    prompt_parts = [
        "Analyze the provided Class 10 maths question and student attempt.",
        f"Manual question text (if provided): {question_text or 'None'}",
        f"Manual attempt steps (if provided): {json.dumps(manual_attempt_steps) if manual_attempt_steps else 'None'}",
        f"Student's explanation of their thinking: {student_explanation or 'None'}",
        "Extract the complete question and every handwritten solution step in exact order, "
        "identify the first incorrect step (or null if all steps are valid), and generate 5 progressive hints.",
    ]

    contents: list[object] = [EXTRACTION_SYSTEM_PROMPT, "\n".join(prompt_parts)]

    if question_image is not None:
        contents.append("IMAGE 1: Mathematics Question:")
        contents.append(
            types.Part.from_bytes(
                data=question_image.enhanced_bytes,
                mime_type="image/png",
            )
        )

    if attempt_image is not None:
        contents.append("IMAGE 2: Student Handwritten Attempt:")
        contents.append(
            types.Part.from_bytes(
                data=attempt_image.enhanced_bytes,
                mime_type="image/png",
            )
        )

    candidate_models = list(dict.fromkeys([settings.gemini_model, *FALLBACK_VISION_MODELS]))
    last_error_msg = (
        "The AI vision service could not process your request right now. "
        "Please try a clearer image, enter your steps manually, or use Demo Mode."
    )

    for model_name in candidate_models:
        for attempt_idx in range(MAX_TRANSIENT_RETRIES_PER_MODEL):
            try:
                logger.info(
                    "Stage=vision_request model=%s attempt=%d has_q_img=%s has_a_img=%s",
                    model_name,
                    attempt_idx + 1,
                    question_image is not None,
                    attempt_image is not None,
                )
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=VisionExtractionOutput,
                        temperature=0.1,
                        max_output_tokens=4096,
                    ),
                )
                raw_text = (response.text or "").strip()
                try:
                    return parse_vision_response(raw_text)
                except (ValueError, json.JSONDecodeError, ValidationError) as parse_exc:
                    logger.warning(
                        "Stage=vision_parse model=%s error_type=%s — attempting controlled repair",
                        model_name,
                        type(parse_exc).__name__,
                    )
                    if not raw_text:
                        raise VisionServiceError(
                            "The AI vision service returned an empty response. Please try again or enter your steps manually."
                        ) from parse_exc
                    try:
                        return _repair_json_with_model(client, types, model_name, raw_text)
                    except (ValueError, json.JSONDecodeError, ValidationError) as repair_exc:
                        logger.warning(
                            "Stage=vision_repair_failed model=%s error_type=%s",
                            model_name,
                            type(repair_exc).__name__,
                        )
                        raise VisionServiceError(
                            "The AI vision service returned an unreadable structured response. "
                            "Please try again or enter your steps manually."
                        ) from repair_exc
            except VisionServiceError:
                raise
            except Exception as exc:
                category, safe_msg = _classify_api_error(exc)
                http_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
                logger.warning(
                    "Stage=vision_api_call model=%s attempt=%d category=%s status=%s error_type=%s",
                    model_name,
                    attempt_idx + 1,
                    category,
                    http_code,
                    type(exc).__name__,
                )
                last_error_msg = safe_msg

                # Never retry auth or bad request errors
                if category in ("auth", "bad_request"):
                    raise VisionServiceError(safe_msg) from exc
                # If model is 404 / deprecated, skip immediately to next fallback model
                if category == "model_not_found":
                    break
                # Retry transient high demand / rate limit / network errors briefly, then try fallback model
                if attempt_idx + 1 < MAX_TRANSIENT_RETRIES_PER_MODEL:
                    time.sleep(0.8 * (attempt_idx + 1))

    raise VisionServiceError(last_error_msg)
