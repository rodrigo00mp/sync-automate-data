import os
import time
import datetime as dt
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import text, create_engine
from dotenv import load_dotenv
from .utils import normalize_email, split_name

load_dotenv()
ENGINE = create_engine(os.getenv("MYSQL_URI"), pool_pre_ping=True, future=True)
CSV_PATH = os.getenv("CRM_CSV", "data/crm_export.csv")


def run() -> dict:
    started = datetime.now(timezone.utc)
    processed = 0
    try:
        df = pd.read_csv(CSV_PATH)

        # Clean
        df["email"] = df["email"].map(normalize_email)
        df[["first_name", "last_name"]] = df["full_name"].apply(
            lambda s: pd.Series(split_name(s))
        )

        # Dedupe by (email, program_code)
        df = df.drop_duplicates(
            subset=["email", "program_code"], keep="last").reset_index(drop=True)

        with ENGINE.begin() as c:
            # Upsert students (email/external_id are UNIQUE in schema)
            for _, r in df.iterrows():
                c.execute(
                    text("""
                        INSERT INTO students (external_id, email, first_name, last_name)
                        VALUES (:external_id, :email, :first_name, :last_name)
                        ON DUPLICATE KEY UPDATE
                          email=VALUES(email),
                          first_name=VALUES(first_name),
                          last_name=VALUES(last_name)
                    """),
                    dict(
                        external_id=str(r["external_id"]),
                        email=r["email"],
                        first_name=r["first_name"],
                        last_name=r["last_name"],
                    ),
                )

            # Upsert enrollments (UNIQUE student_id+program_code)
            for _, r in df.iterrows():
                sid = c.execute(
                    text("SELECT id FROM students WHERE external_id = :ext"),
                    dict(ext=str(r["external_id"])),
                ).scalar_one()
                c.execute(
                    text("""
                        INSERT INTO enrollments (student_id, program_code, status)
                        VALUES (:sid, :program_code, :status)
                        ON DUPLICATE KEY UPDATE
                          status=VALUES(status)
                    """),
                    dict(
                        sid=sid,
                        program_code=r["program_code"],
                        status=r["status"],
                    ),
                )
                processed += 1

            # Job log
            c.execute(
                text("""
                    INSERT INTO job_runs (job_name, started_at, finished_at, success, records_processed, error_message)
                    VALUES ('ingest_crm', :s, :f, 1, :n, NULL)
                """),
                dict(s=started, f=dt.datetime.utcnow(), n=processed),
            )

        return {"ok": True, "records_processed": processed}

    except Exception as ex:
        with ENGINE.begin() as c:
            c.execute(
                text("""
                    INSERT INTO job_runs (job_name, started_at, finished_at, success, records_processed, error_message)
                    VALUES ('ingest_crm', :s, :f, 0, :n, :e)
                """),
                dict(s=started, f=dt.datetime.utcnow(), n=processed, e=str(ex)),
            )
        return {"ok": False, "error": str(ex)}
