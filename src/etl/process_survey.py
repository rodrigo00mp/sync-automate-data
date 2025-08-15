import os
import time
import datetime as dt
import pandas as pd
from sqlalchemy import text, create_engine
from dotenv import load_dotenv

load_dotenv()
ENGINE = create_engine(os.getenv("MYSQL_URI"), pool_pre_ping=True, future=True)
CSV_PATH = os.getenv("SURVEY_CSV", "data/survey_responses.csv")


def categorize_comment(comment: str) -> str:
    t = (comment or "").lower()
    if "pago" in t or "billing" in t or "factura" in t:
        return "billing"
    if "acceso" in t or "canvas" in t or "login" in t:
        return "access"
    return "general"


def run() -> dict:
    started = dt.datetime.now(dt.timezone.utc)
    processed = 0
    try:
        df = pd.read_csv(CSV_PATH)

        with ENGINE.begin() as c:
            for _, r in df.iterrows():
                # insert raw survey
                c.execute(
                    text("""
                        INSERT INTO survey_responses (external_student_id, score, comment)
                        VALUES (:sid, :score, :comment)
                    """),
                    dict(sid=str(r["external_student_id"]), score=int(
                        r["score"]), comment=r["comment"]),
                )

                # business rule: detractors (<=6) → case
                if int(r["score"]) <= 6:
                    category = categorize_comment(r["comment"])
                    priority = "high" if category in (
                        "billing", "access") else "normal"

                    # resolve student_id if known
                    sid_db = c.execute(
                        text("SELECT id FROM students WHERE external_id=:ext"),
                        dict(ext=str(r["external_student_id"]))
                    ).scalar()

                    c.execute(
                        text("""
                            INSERT INTO cases (student_id, category, priority, status, source, notes)
                            VALUES (:sid, :cat, :prio, 'open', 'qualtrics', :notes)
                        """),
                        dict(sid=sid_db, cat=category,
                             prio=priority, notes=r["comment"])
                    )
                    processed += 1

            # job log
            c.execute(
                text("""
                    INSERT INTO job_runs (job_name, started_at, finished_at, success, records_processed)
                    VALUES ('process_survey', :s, :f, 1, :n)
                """),
                dict(s=started, f=dt.datetime.now(
                    dt.timezone.utc), n=processed)
            )

        return {"ok": True, "cases_created": processed}

    except Exception as ex:
        with ENGINE.begin() as c:
            c.execute(
                text("""
                    INSERT INTO job_runs (job_name, started_at, finished_at, success, records_processed, error_message)
                    VALUES ('process_survey', :s, :f, 0, :n, :e)
                """),
                dict(s=started, f=dt.datetime.now(
                    dt.timezone.utc), n=processed, e=str(ex))
            )
        return {"ok": False, "error": str(ex)}
