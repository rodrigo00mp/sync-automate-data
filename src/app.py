from fastapi import FastAPI
from .db import ping
from sqlalchemy import text, create_engine
import os
from dotenv import load_dotenv

from .etl.ingest_crm import run as run_ingest_crm
from .etl.process_survey import run as run_process_survey

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import timezone, datetime

app = FastAPI(title="Data Sync & Quality Hub")
ENGINE = create_engine(os.getenv("MYSQL_URI"), pool_pre_ping=True, future=True)

SCHEDULER_ENABLED = os.getenv("SCHEDULER_ENABLED", "true").lower() == "true"
scheduler = BackgroundScheduler(timezone="UTC")


@app.on_event("startup")
def startup():
    if SCHEDULER_ENABLED:
        scheduler.add_job(
            run_ingest_crm,
            CronTrigger(minute="5"),
            id="crm ingest",
            replace_existing=True,
            misfire_grace_time=300,
            coalesce=True
        ),
        scheduler.add_job(
            run_process_survey,
            CronTrigger(hour="6", minute="0"),
            id="survey_process",
            replace_existing=True,
            misfire_grace_time=1800,
            coalesce=True
        )
        scheduler.start()


@app.on_event("shutdown")
def shutdown():
    if SCHEDULER_ENABLED and scheduler.running:
        scheduler.shutdown(wait=False)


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


@app.get("/scheduler/status")
def scheduler_status():
    if not SCHEDULER_ENABLED:
        return {"enabled": False, "jobs": []}

    if not scheduler.running:
        return {"enabled": True, "running": False, "jobs": []}

    jobs = []
    for j in scheduler.get_jobs():
        jobs.append({
            "id": j.id,
            "trigger": str(j.trigger),
            "next_run_time": j.next_run_time.isoformat() if j.next_run_time else None,
            "max_instances": getattr(j, "max_instances", 1),
            "coalesce": getattr(j, "coalesce", False),
            "misfire_grace_time": getattr(j, "misfire_grace_time", None),
        })
    return {"enabled": True, "running": True, "jobs": jobs}
