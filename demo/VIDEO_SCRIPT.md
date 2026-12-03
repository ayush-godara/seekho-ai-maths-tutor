# ThinkBack AI — 5-Minute Demo Video Script & Checklist

**Target Duration:** 4:45 – 5:00 (strictly under 5 minutes)
**Mode Demonstrated:** Deterministic Demo Mode + Live SymPy Verification (no API key required; if `GEMINI_API_KEY` is configured in `.env`, Live Gemini Vision Mode can also be shown with `demo/sample_images/`).
**Recording Setup:** Backend running on `http://127.0.0.1:8000`, Frontend running on `http://localhost:5173` (or `http://127.0.0.1:5173`). Have `demo/sample_images/` ready if demonstrating file upload.

---

## Recording Timeline

### 0:00 – 0:30 | Introduction: Why Conventional AI Maths Tutors Fail
- **On Screen:** ThinkBack AI Landing Page (`/`), scrolling smoothly to the *Conventional AI Chatbot vs ThinkBack AI* comparison card.
- **Narration:**
  > "Hi, I'm presenting **ThinkBack AI** — an adaptive AI maths tutor for Class 10 students. When a student gets a maths problem wrong, conventional chatbots ignore the student's notebook and print a perfect solution from scratch. That gives the final answer, but it never teaches the student *where* their own thinking broke down. ThinkBack AI solves this with one core philosophy: *Don't just correct the answer. Understand the mistake.*"

### 0:30 – 1:15 | Product Overview & Learning Workspace
- **On Screen:** Click **Start Learning** → Learning Workspace (`/workspace`). Show Panel A (Math Question), Panel B (My Attempt), drag-and-drop image upload + manual fallback, and switch briefly to the **Demo Scenarios** tab showing all 8 Class 10 topics.
- **Narration:**
  > "In the Learning Workspace, a student uploads a photo of their maths question in Panel A and a photo of their handwritten notebook attempt in Panel B—or types the steps directly. ThinkBack AI also includes a clearly labelled Deterministic Demo Mode covering 8 Class 10 CBSE/NCERT topics—from Linear and Quadratic Equations to Trigonometry and Statistics—so every flow is verifiable even without external API keys."

### 1:15 – 2:15 | Step-Level Mistake Detection (Signature Feature)
- **On Screen:** Open the featured scenario **`Distributive Property in Linear Equations`** (`linear_distributive`: `2(x + 3) = 14`, steps `2(x + 3) = 14`, `2x + 3 = 14`, `2x = 11`, `x = 5.5`), or use **Fill sample equation** + **Analyze My Thinking** in Manual SymPy Mode (showing the 5-stage processing pipeline). Highlight the **Mistake Map**, the **Step-by-Step Notebook Breakdown**, **SymPy Verified** badge, and the **Where Your Thinking Changed — Step 2** spotlight.
- **Narration:**
  > "Notice what happens after analysis. Rather than marking everything wrong, ThinkBack AI separates Step 1 (`Correct`), Step 2 (`Needs attention — Incorrect distribution`), and Steps 3 and 4 (`Dependent on earlier error`), verified symbolically with SymPy. In the spotlight card, it explains *why* the mistake happened—and notice the tutor's opening message: *'You multiplied 2 by x, but what happened to the 3 inside the bracket?'* It never spoils the full solution upfront."

### 2:15 – 3:00 | Persona 1: Quick Learner Demonstration
- **On Screen:** Click **Student 1: Quick Learner** in the Live Persona Simulator. Execute Turn 1 (*"Oh! I forgot to multiply 2 by 3..."*), Turn 2 (`2x + 6 = 14` step retry verified by SymPy), and Turn 3 (Final Reflection).
- **Narration:**
  > "Let's watch two different students go through our adaptive state machine. First, Student 1 — a Quick Learner. After a single gentle nudge at Hint Level 1, they spot the missing `2 × 3`. Our state machine recognizes their understanding immediately without over-explaining, unlocks the Retry Step box, verifies `2x + 6 = 14` symbolically with SymPy, and closes with a short conceptual reflection."

### 3:00 – 4:00 | Persona 2: Struggling Learner Demonstration
- **On Screen:** Open a fresh session on the same problem and select **Student 2: Struggling**. Step through Turn 1 (*"I don't understand. Isn't 3 just a constant?"*), Turn 2 (*"Still confused..."*), Turn 3 (breakthrough after `3(a + 2) = 3a + 6`), Turn 4 (Retry Step), and Turn 5 (Reflection). Point to the **Hint Progression (L1 → L2 → L3)** and **Strategy Badge** changing live.
- **Narration:**
  > "Now watch Student 2 — a Struggling Learner on the exact same mistake. When they say *'I don't understand'*, the tutoring state machine increments failed attempts, switches strategy to a Conceptual Clue (Level 2), and when they remain confused, automatically adapts to Level 3: simpler language and a concrete parallel example (`3(a + 2) = 3a + 6`). Once it clicks, they retry Step 2, SymPy confirms `2x + 6 = 14`, and the session saves to Learning History."

### 4:00 – 4:40 | Technical Architecture & Learning History
- **On Screen:** Navigate to **Learning History** (`/history`) showing saved SQLite sessions and the real **Conceptual Weakness Tracker**, then briefly flash the codebase structure (`vision_service.py`, `math_validator.py`, `tutor_service.py`) or Mermaid architecture diagram in `README.md`.
- **Narration:**
  > "Every session persists in SQLite across four relational tables, powering a real Conceptual Weakness Tracker based strictly on stored attempts. Under the hood, FastAPI orchestrates Pillow image preprocessing, configurable Gemini Vision OCR with uncertainty flagging, SymPy symbolic step validation, and our structured tutoring state machine."

### 4:40 – 5:00 | Closing
- **On Screen:** Return to the Session Diagnosis view or Landing hero.
- **Narration:**
  > "ThinkBack AI is built around one central idea: students don't learn by reading someone else's perfect answer—they learn when a tutor meets them at the exact step where their thinking shifted. Thank you for watching."

---

## Pre-Recording Checklist

- [ ] `.env` checked (no real API keys shown on screen during recording).
- [ ] Backend running cleanly (`uvicorn app.main:app --app-dir backend --port 8000`).
- [ ] Frontend running cleanly (`npm run dev` in `frontend/`).
- [ ] Browser zoom at 100% (1280×800 or 1920×1080) with clean bookmarks bar hidden.
- [ ] Verify both **Quick Learner** and **Struggling Learner** flows execute cleanly.
- [ ] Show **Learning History** after completing the sessions so the Conceptual Weakness Tracker displays real data.
- [ ] Keep total recording under 5:00 and replace the placeholder link in `README.md`.
