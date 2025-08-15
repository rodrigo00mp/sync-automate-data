from fastapi import FastAPI
from .db import ping

app = FastAPI(title="Data Sync & Quality Hub")


@app.get("/health")
def health():
    try:
        ok = ping() == 1
        return {"status": "ok" if ok else "db_error"}
    except Exception as e:
        return {"status": "error", "details": str(e)}
