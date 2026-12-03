from datetime import datetime, timezone
import json
from typing import Optional

from app.database.db import get_connection
from app.schemas.analysis import AnalysisResult, SolutionStep
from app.schemas.session import SessionDetail, SessionSummary, SessionsListResponse, WeaknessStat
from app.schemas.tutor import LearnerState, TutorMessage


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_analysis_session(
    analysis: AnalysisResult,
    learner_state: LearnerState,
    initial_tutor_message: str,
    db_path: str | None = None,
) -> None:
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO learning_sessions (id, question, recognized_attempt, created_at, analysis_result)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                analysis.session_id,
                analysis.question,
                json.dumps(analysis.recognized_attempt),
                created_at,
                analysis.model_dump_json(),
            ),
        )

        for step in analysis.steps:
            conn.execute(
                """
                INSERT INTO solution_steps (session_id, step_number, expression, status, error_category)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    analysis.session_id,
                    step.step_number,
                    step.expression,
                    step.status,
                    step.error_category,
                ),
            )

        conn.execute(
            """
            INSERT INTO tutoring_interactions (session_id, message_type, message, hint_level, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                analysis.session_id,
                "tutor",
                initial_tutor_message,
                learner_state.current_hint_level,
                created_at,
            ),
        )

        conn.execute(
            """
            INSERT INTO learner_progress (
                session_id, failed_attempts, understanding_status, concept, final_reflection, state_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                analysis.session_id,
                learner_state.failed_attempts,
                learner_state.understanding_status,
                learner_state.concept,
                learner_state.final_reflection,
                learner_state.model_dump_json(),
            ),
        )


def replace_session_steps(
    session_id: str,
    analysis: AnalysisResult,
    learner_state: LearnerState,
    db_path: str | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE learning_sessions
            SET question = ?, recognized_attempt = ?, analysis_result = ?
            WHERE id = ?
            """,
            (
                analysis.question,
                json.dumps(analysis.recognized_attempt),
                analysis.model_dump_json(),
                session_id,
            ),
        )
        conn.execute("DELETE FROM solution_steps WHERE session_id = ?", (session_id,))
        for step in analysis.steps:
            conn.execute(
                """
                INSERT INTO solution_steps (session_id, step_number, expression, status, error_category)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    step.step_number,
                    step.expression,
                    step.status,
                    step.error_category,
                ),
            )
        conn.execute(
            """
            UPDATE learner_progress
            SET failed_attempts = ?, understanding_status = ?, concept = ?, final_reflection = ?, state_json = ?
            WHERE session_id = ?
            """,
            (
                learner_state.failed_attempts,
                learner_state.understanding_status,
                learner_state.concept,
                learner_state.final_reflection,
                learner_state.model_dump_json(),
                session_id,
            ),
        )


def append_interaction(
    session_id: str,
    message_type: str,
    message: str,
    hint_level: int,
    db_path: str | None = None,
) -> TutorMessage:
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tutoring_interactions (session_id, message_type, message, hint_level, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, message_type, message, hint_level, created_at),
        )
        return TutorMessage(
            id=cursor.lastrowid,
            message_type=message_type,  # type: ignore[arg-type]
            message=message,
            hint_level=hint_level,
            created_at=created_at,
        )


def update_learner_state(
    learner_state: LearnerState,
    db_path: str | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE learner_progress
            SET failed_attempts = ?,
                understanding_status = ?,
                concept = ?,
                final_reflection = ?,
                state_json = ?
            WHERE session_id = ?
            """,
            (
                learner_state.failed_attempts,
                learner_state.understanding_status,
                learner_state.concept,
                learner_state.final_reflection,
                learner_state.model_dump_json(),
                learner_state.session_id,
            ),
        )


def get_session_detail(session_id: str, db_path: str | None = None) -> Optional[SessionDetail]:
    with get_connection(db_path) as conn:
        session_row = conn.execute(
            "SELECT * FROM learning_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        if not session_row:
            return None

        analysis = AnalysisResult.model_validate_json(session_row["analysis_result"])

        step_rows = conn.execute(
            "SELECT * FROM solution_steps WHERE session_id = ? ORDER BY step_number ASC",
            (session_id,),
        ).fetchall()
        # Keep rich explanation metadata from analysis.steps when available
        analysis_step_map = {s.step_number: s for s in analysis.steps}
        steps: list[SolutionStep] = []
        for row in step_rows:
            existing = analysis_step_map.get(row["step_number"])
            if existing:
                steps.append(existing)
            else:
                steps.append(
                    SolutionStep(
                        step_number=row["step_number"],
                        expression=row["expression"],
                        status=row["status"],
                        error_category=row["error_category"],
                    )
                )

        interaction_rows = conn.execute(
            "SELECT * FROM tutoring_interactions WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
        interactions = [
            TutorMessage(
                id=row["id"],
                message_type=row["message_type"],
                message=row["message"],
                hint_level=row["hint_level"],
                created_at=row["created_at"],
            )
            for row in interaction_rows
        ]

        progress_row = conn.execute(
            "SELECT * FROM learner_progress WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if not progress_row:
            return None
        learner_state = LearnerState.model_validate_json(progress_row["state_json"])

        return SessionDetail(
            id=session_row["id"],
            analysis=analysis,
            steps=steps,
            interactions=interactions,
            learner_state=learner_state,
            created_at=session_row["created_at"],
        )


def list_sessions(db_path: str | None = None) -> SessionsListResponse:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT ls.id, ls.question, ls.created_at, ls.analysis_result,
                   lp.understanding_status, lp.state_json
            FROM learning_sessions ls
            LEFT JOIN learner_progress lp ON ls.id = lp.session_id
            ORDER BY ls.created_at DESC
            """
        ).fetchall()

        summaries: list[SessionSummary] = []
        weakness_counts: dict[str, dict[str, int]] = {}
        resolved_total = 0

        for row in rows:
            analysis = AnalysisResult.model_validate_json(row["analysis_result"])
            state = (
                LearnerState.model_validate_json(row["state_json"])
                if row["state_json"]
                else LearnerState(session_id=row["id"])
            )
            error_cat = (
                analysis.mistake_detail.error_category
                if analysis.mistake_detail
                else "None"
            )
            if state.mistake_corrected or analysis.all_steps_correct:
                resolved_total += 1

            if error_cat != "None":
                entry = weakness_counts.setdefault(error_cat, {"count": 0, "resolved": 0})
                entry["count"] += 1
                if state.mistake_corrected:
                    entry["resolved"] += 1

            summaries.append(
                SessionSummary(
                    id=row["id"],
                    question=analysis.question,
                    topic=analysis.topic,
                    mode=analysis.mode,
                    first_incorrect_step=analysis.first_incorrect_step,
                    error_category=error_cat,
                    understanding_status=row["understanding_status"] or "initial",
                    mistake_corrected=state.mistake_corrected,
                    created_at=row["created_at"],
                )
            )

        weakness_tracker = [
            WeaknessStat(
                error_category=cat,
                count=vals["count"],
                resolved_count=vals["resolved"],
            )
            for cat, vals in sorted(
                weakness_counts.items(), key=lambda item: item[1]["count"], reverse=True
            )
        ]

        return SessionsListResponse(
            sessions=summaries,
            weakness_tracker=weakness_tracker,
            total_sessions=len(summaries),
            resolved_sessions=resolved_total,
        )
