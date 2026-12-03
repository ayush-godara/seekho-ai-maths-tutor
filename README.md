# ThinkBack AI — Don't just correct the answer. Understand the mistake.

ThinkBack AI is an adaptive AI mathematics tutor built for **Class 10 learners** (Seekho AI Intern Stage 1 Assignment). Instead of ignoring a student's work and printing a polished answer from scratch, ThinkBack AI reads the question and the student's attempted solution line-by-line, pinpoints the **first incorrect mathematical step**, diagnoses the conceptual breakdown, and guides the student forward using an adaptive Socratic tutoring state machine.

---

## Demo Video

**Assignment Demonstration (Seekho AI Intern Stage 1):**
- **Watch Demo Video:** https://drive.google.com/file/d/1h9ib8Fn5A7AkgPJeqqgvBlSixdz15Zya/view?usp=sharing
- Demo script & walkthrough reference: [`demo/VIDEO_SCRIPT.md`](demo/VIDEO_SCRIPT.md)

---

## 1. Problem Statement

Across India, Class 10 students preparing for board exams frequently get stuck on multi-step algebra, trigonometry, coordinate geometry, and statistics problems. When a student gets an answer wrong, seeing a brand-new perfect solution rarely fixes the underlying misconception—students need a patient teacher to point to **the exact line in their notebook** where their reasoning changed and ask the right guiding question.

## 2. Why Conventional AI Maths Chatbots Are Insufficient

| Aspect | Conventional AI Chatbot | ThinkBack AI |
| :--- | :--- | :--- |
| **Student Attempt** | Mostly ignored; generates a fresh solution from scratch | Parsed line-by-line and preserved in a vertical step timeline |
| **Error Localization** | Marks the final answer wrong | Isolates the **first broken step** vs downstream carried-forward steps |
| **Mathematical Checking** | Relies purely on LLM confidence | Combines multimodal vision with **SymPy** symbolic step verification |
| **Teaching Style** | Reveals the complete answer immediately | Progressive Socratic hints (Levels 1–5); full solution is gated until engagement |
| **Adaptivity** | Static one-size-fits-all response | Stateful learner model adapts between Quick Learners and Struggling Learners |

## 3. ThinkBack AI's Solution & Key Features

- **Dual-Panel Learning Workspace**: Upload photos (JPEG, PNG, WEBP) of both the maths question and handwritten notebook attempt—or enter equations manually.
- **5-Stage Diagnostic Pipeline**: Visualizes *Reading question → Understanding handwriting → Breaking down solution → Checking mathematical steps → Finding where thinking changed*.
- **Honest Confidence & Verification Badges**: Clearly distinguishes `SymPy Verified` algebraic checks from `AI Conceptual Analysis` and `Deterministic Demo Engine`, and flags uncertain handwriting for student confirmation rather than fabricating symbols.
- **Mistake Map & First-Error Spotlight**: Separates `Correct`, `Needs attention`, and `Dependent on earlier error` steps with side-by-side conceptual contrast and visual breakdowns.
- **Adaptive Socratic Tutoring State Machine**: Tracks `current_hint_level` (1–5), `failed_attempts`, `understanding_status`, `teaching_strategy`, and `response_history`.
- **Two Built-in Student Personas**: Interactive simulator for **Student 1 (Quick Learner)** and **Student 2 (Struggling Learner)** running against real backend endpoints.
- **SymPy-Verified Re-attempt & Final Reflection**: Students retry the broken step, get symbolic verification, and reflect on *"What did you learn from your mistake?"*.
- **Learning History & Conceptual Weakness Tracker**: Persists sessions in SQLite and aggregates real recurring error categories across stored sessions.

---

## 4. System Architecture

```mermaid
flowchart LR
    UI["React + Vite + Tailwind UI"] -->|Multipart / JSON| API["FastAPI REST API"]

    subgraph Backend Services
        API --> IMG["Image Processor (Pillow)"]
        IMG --> VIS["Vision Service (Gemini Multimodal)"]
        VIS --> SYM["Math Validator (SymPy)"]
        API --> DEMO["Demo Engine (8 Class 10 Scenarios)"]
        SYM --> DIAG["Diagnosis Service"]
        DEMO --> DIAG
        DIAG --> TUTOR["Adaptive Socratic State Machine"]
    end

    TUTOR <--> DB[("SQLite Storage\nsessions, steps, interactions, progress")]
```

---

## 5. Technology Stack

- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, Framer Motion, Lucide React, React Router DOM
- **Backend**: Python, FastAPI, Pydantic / Pydantic Settings, Uvicorn
- **AI & Symbolic Math**: Google Gemini API (`google-genai`, model configurable via `GEMINI_MODEL`), SymPy (`sympy`)
- **Image Processing**: Pillow (`PIL`) for JPEG/PNG/WEBP validation, EXIF orientation correction, autocontrast, contrast/sharpness enhancement, and resizing
- **Storage**: SQLite (`sqlite3`) with 4 relational tables (`learning_sessions`, `solution_steps`, `tutoring_interactions`, `learner_progress`)
- **Testing**: `pytest` + FastAPI `TestClient` (`httpx`)

---

## 6. How Handwriting Analysis & Error Detection Work

1. **Image Validation & Preprocessing (`image_processor.py`)**: Validates MIME type, file signature, resolution, and size limit (`MAX_IMAGE_SIZE_MB`); normalizes EXIF orientation and enhances contrast/sharpness with Pillow.
2. **Multimodal Extraction (`vision_service.py`)**: Sends enhanced images to Gemini with strict instructions to transcribe the student's steps faithfully (preserving mistakes) and flag any illegible/blurry expressions in `uncertain_expressions`.
3. **Symbolic Verification (`math_validator.py`)**: Parses equations and expressions with SymPy (`implicit_multiplication_application`, `convert_xor`). Compares consecutive step solution sets and algebraic equivalence:
   - Marks valid transitions as `correct`.
   - Marks the first broken transition as `incorrect` (`Incorrect distribution`, `Sign error`, `Incorrect factorization`, `Incorrect equation transformation`, etc.).
   - Marks subsequent steps that validly follow from the flawed line as `dependent_error` ("Dependent on earlier error").
   - When steps contain geometry/text prose that SymPy cannot parse, `sympy_verified` remains `False` and the UI explicitly labels the check as conceptual/demo rather than claiming symbolic proof.

---

## 7. Adaptive Tutoring State Machine

Each session maintains a persistent `LearnerState`:
- `current_mistake_step`
- `current_hint_level` (`1` Gentle Nudge → `2` Conceptual Clue → `3` Guided Example → `4` Partial Guidance → `5` Clear Explanation)
- `failed_attempts`
- `understanding_status` (`initial`, `exploring`, `confused`, `understood`, `corrected`, `completed`)
- `teaching_strategy` (`socratic_nudge`, `conceptual_clue`, `simpler_example`, `partial_scaffold`, `direct_breakdown`, `verify_and_praise`)

### Quick Learner vs Struggling Learner Behavior

- **Student 1 (Quick Learner)**: Receives Step 2 nudge → recognizes the missing `2 × 3 = 6` distribution → tutor praises concisely without over-explaining → student submits `2x + 6 = 14` (verified by SymPy) → completes brief reflection.
- **Student 2 (Struggling Learner)**: Expresses confusion ("Isn't 3 just a constant?") → state machine increments `failed_attempts`, detects confusion, advances to Hint Level 2 (`conceptual_clue`), and on continued confusion automatically switches to `simpler_example` (Level 3: `3(a + 2) = 3a + 6`) in simpler language → student connects the pattern → retries Step 2 → completes reflection.

---

## 8. Setup & Installation (Fresh Windows Machine)

### Prerequisites
- **Python 3.11+** (verified on Python 3.14.2) — ensure `python` is added to PATH during installation
- **Node.js 20+** and **npm 10+** (verified on Node v24.15.0 / npm 11.12.1)

### Step 1 — Environment Configuration (Optional for Demo Mode)
From the repository root in **PowerShell**:

```powershell
Copy-Item .env.example .env
```

Leave `GEMINI_API_KEY=` empty to run **Demo Mode** and **Manual SymPy Mode** immediately, or paste your Google Gemini API key to enable **Live Gemini Vision Mode**.

### Step 2 — Backend Setup & Start (PowerShell Terminal 1)

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

*(macOS / Linux alternative: `python3 -m venv backend/.venv && source backend/.venv/bin/activate && pip install -r backend/requirements.txt && uvicorn app.main:app --app-dir backend --reload --port 8000`)*

The SQLite database (`backend/data/thinkback.db`) is created and initialized automatically on backend startup.

### Step 3 — Frontend Setup & Start (PowerShell Terminal 2)

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** (or **http://127.0.0.1:5173**) in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## 9. Operating Modes & API Key Requirements

ThinkBack AI clearly distinguishes three execution modes in the UI and API responses (`mode` field):

| Mode | Identifier | API Key Required? | How It Works |
| :--- | :--- | :--- | :--- |
| **Demo Mode** | `deterministic_demo` | **No** | Runs 8 verified Class 10 scenarios across Linear Equations, Quadratic Equations, Polynomials, AP, Trigonometry, Coordinate Geometry, Triangles, and Statistics—with Quick Learner & Struggling Learner persona flows and SymPy checks where parseable. |
| **Manual SymPy Mode** | `manual_sympy` | **No** | Evaluates user-typed algebraic questions and steps directly with SymPy (`validate_steps_with_sympy`) and runs the adaptive Socratic tutoring state machine + SymPy-verified step re-attempts. |
| **Live Gemini Vision Mode** | `live_ai` | **Yes** (`GEMINI_API_KEY`) | Preprocesses uploaded or camera-captured photos via Pillow, transcribes question & handwritten steps using `gemini-3.5-flash-lite` (flagging uncertain handwriting), cross-checks algebra with SymPy, and uses Gemini + the learner state machine for tutoring. |

### Do Other Users Need Their Own Gemini API Key?
- **Running locally after cloning this repository:** Local users need their own `GEMINI_API_KEY` in `.env` **only** if they want to analyze uploaded or camera-clicked photographs via Live Gemini Vision Mode. **Demo Mode** and **Manual SymPy Mode** work completely out of the box without any API key.
- **If an image is uploaded without `GEMINI_API_KEY`:** ThinkBack AI refuses to fabricate handwriting recognition and clearly explains how to either add a key, enter steps manually for SymPy analysis, or open Demo Mode.
- **Hosted deployment:** `GEMINI_API_KEY` lives exclusively on the backend server (never sent to the browser). If you deploy the backend with your own server-side `GEMINI_API_KEY`, visitors can use Live Gemini Vision Mode without entering their own key.

---

## 10. Data Retention & Privacy (SQLite Storage)

Sessions persist locally in `backend/data/thinkback.db` (excluded from Git via `.gitignore`) across four tables:
- `learning_sessions`: Session ID, question text, JSON list of recognized steps, timestamp, and serialized `analysis_result`.
- `solution_steps`: Per-step number, expression, validation status (`correct`, `incorrect`, `dependent_error`, `not_evaluated`), and error category.
- `tutoring_interactions`: Student/tutor messages, hint levels, and timestamps.
- `learner_progress`: Failed attempts count, understanding status, underlying concept, final reflection text, and `state_json`.

**What happens to uploaded images:**
- Original raw uploaded image files are processed in memory and **never** written to an `uploads/` directory on disk.
- To support the **"View Photos"** preview when revisiting past sessions, a resized (`<= 960px`) JPEG thumbnail (`data:image/jpeg;base64,...`) is stored inside `learning_sessions.analysis_result` in `backend/data/thinkback.db`. Delete `backend/data/thinkback.db` at any time to clear all local session history and image previews.

---

## 11. REST API Reference

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend readiness, AI configuration, and SymPy availability |
| `POST` | `/api/analyze` | Multipart upload for question/attempt images or text; returns `AnalysisResult` |
| `POST` | `/api/analyze/confirm-steps` | Confirm or edit recognized steps and re-run validation |
| `POST` | `/api/tutor/hint` | Request progressive hint or simpler explanation |
| `POST` | `/api/tutor/respond` | Submit student reasoning to the adaptive tutoring state machine |
| `POST` | `/api/tutor/reattempt` | Submit corrected step for SymPy / pattern verification |
| `POST` | `/api/tutor/reflect` | Submit final learning reflection |
| `POST` | `/api/tutor/reveal-solution` | Reveal full worked solution (gated until guided engagement) |
| `GET` | `/api/sessions` | List saved sessions and aggregated Conceptual Weakness Tracker |
| `GET` | `/api/sessions/{session_id}` | Retrieve full session details, steps, interactions, and state |
| `GET` | `/api/demo/scenarios` | List all 8 Class 10 demo scenarios |
| `GET` | `/api/demo/scenarios/{id}` | Retrieve scenario details + Quick/Struggling persona scripts |
| `POST` | `/api/demo/start` | Start a persistent demo session in SQLite |

---

## 12. Testing & Actual Verification Results

Run the automated backend test suite (`SymPy` math validation, adaptive tutoring state machine, Gemini Vision JSON parsing & error classification, image upload & file-size limits, step confirmation, all 8 demo scenarios, and end-to-end API flows):

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

**Observed Backend Result:** `22 passed` (`test_math_validator.py`, `test_tutor_state_machine.py`, `test_api_flows.py`, `test_vision_parser.py`).

Build and type-check the frontend:

```powershell
cd frontend
npm run build
```

**Observed Frontend Result:** `tsc -b && vite build` succeeded with 0 TypeScript or bundling errors.

---

## 13. Screenshots

All screenshots below were captured from the live local application running in Demo & SymPy Mode (`http://127.0.0.1:5173`):

### Landing Page
![ThinkBack AI Landing Page](docs/screenshots/01-landing-page.png)

### Learning Workspace (Upload from Device, Camera Capture & Manual Entry)
![ThinkBack AI Learning Workspace](docs/screenshots/02-learning-workspace.png)

### Class 10 Demo Scenarios (8 Topics, Quick & Struggling Learner Launchers)
![ThinkBack AI Demo Scenarios](docs/screenshots/03-demo-scenarios.png)

### Step-Level Mistake Diagnosis & Adaptive Struggling Learner Flow
![ThinkBack AI Mistake Diagnosis and Adaptive Tutor](docs/screenshots/04-mistake-diagnosis-struggling-learner.png)

### Learning History & Conceptual Weakness Tracker
![ThinkBack AI Learning History](docs/screenshots/05-learning-history.png)

---

## 14. Known Limitations & Future Improvements

### Known Limitations
- **Live Handwriting OCR**: Requires a valid `GEMINI_API_KEY` with network access; without it, image OCR is intentionally disabled rather than simulated, while Demo Mode and Manual SymPy Mode remain fully functional.
- **Symbolic Math Scope**: SymPy verifies algebraic equations and expressions (Linear, Quadratic, Polynomials). Geometry theorems (Triangles BPT) and word-heavy Statistics problems fall back to AI reasoning or deterministic domain rules and are explicitly marked as non-SymPy-proven.
- **Single-User Local Persistence**: Uses local SQLite (`backend/data/thinkback.db`) suitable for local prototype demonstration without authentication overhead.

### Future Improvements
- **Regional Language Support**: Deliver Socratic hints and conceptual explanations in Hindi and regional Indian languages to align with Seekho's learner base.
- **Expanded Symbolic Coverage**: Add SymPy trigonometry identity verification and step-by-step coordinate geometry checks.
- **Multi-User Classrooms**: Add optional student accounts and teacher analytics dashboards.

---

## 15. Third-Party Libraries & Credits

- [FastAPI](https://fastapi.tiangolo.com/) & [Pydantic](https://docs.pydantic.dev/) — API framework and structured schema validation
- [SymPy](https://www.sympy.org/) — Symbolic algebraic verification
- [Pillow](https://python-pillow.org/) — Image validation and enhancement
- [Google GenAI SDK](https://github.com/googleapis/python-genai) — Multimodal Gemini integration
- [React](https://react.dev/), [Vite](https://vite.dev/), [Tailwind CSS](https://tailwindcss.com/), [Framer Motion](https://www.framer.com/motion/), [Lucide Icons](https://lucide.dev/) — Frontend UI
