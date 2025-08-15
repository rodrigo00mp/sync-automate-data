from fastapi import FastAPI
from .db import ping
from sqlalchemy import text, create_engine
import os
from dotenv import load_dotenv

from .etl.ingest_crm import run as run_ingest_crm
from .etl.process_survey import run as run_process_survey

app = FastAPI(title="Data Sync & Quality Hub")
ENGINE = create_engine(os.getenv("MYSQL_URI"), pool_pre_ping=True, future=True)


@app.get("/health")
def health():
    try:
        ok = ping() == 1
        return {"status": "ok" if ok else "db_error"}
    except Exception as e:
        return {"status": "error", "details": str(e)}


@app.post('/run/ingest_crm')
def run_ingest():
    result = run_ingest_crm()

    return {"job": "ingest_crm", **result}


@app.get("/reports/enrollment")
def enrollment_report():
    with ENGINE.connect() as c:
        rows = c.execute(
            text("""SELECT program_code, status, COUNT(*) AS cnt 
                 FROM enrollments GROUP BY program_code, status 
                 ORDER BY program_code, status""")
        ).mappings().all()
    return {"data": [dict(r) for r in rows]}


@app.post("/run/process_survey")
def run_survey():
    results = run_process_survey()
    return {"job": "process_survey", **results}


@app.get("/reports/cases")
def cases_report():
    with ENGINE.connect() as c:
        rows = c.execute(
            text("""SELECT category, priority, status, COUNT(*) AS cnt
                 FROM cases GROUP BY category, priority, status""")
        ).mappings().all()
    return {"data": [dict(r) for r in rows]}
