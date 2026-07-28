import os

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .checker import run_checks
from .database import Base, SessionLocal, engine, get_db
from .models import Monitor
from .schemas import MonitorCreate, MonitorOut

CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "30"))

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Uptime Monitor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

scheduler = BackgroundScheduler()


def scheduled_job() -> None:
    db = SessionLocal()
    try:
        run_checks(db)
    finally:
        db.close()


@app.on_event("startup")
def start_scheduler() -> None:
    scheduled_job()
    scheduler.add_job(scheduled_job, "interval", seconds=CHECK_INTERVAL_SECONDS)
    scheduler.start()


@app.on_event("shutdown")
def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)


@app.post("/monitors", response_model=MonitorOut, status_code=201)
def create_monitor(payload: MonitorCreate, db: Session = Depends(get_db)):
    monitor = Monitor(url=str(payload.url))
    db.add(monitor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="URL already monitored")
    db.refresh(monitor)
    return _to_monitor_out(monitor)


@app.get("/monitors", response_model=list[MonitorOut])
def list_monitors(db: Session = Depends(get_db)):
    monitors = db.execute(select(Monitor)).scalars().all()
    return [_to_monitor_out(m) for m in monitors]


@app.delete("/monitors/{monitor_id}", status_code=204)
def delete_monitor(monitor_id: int, db: Session = Depends(get_db)):
    monitor = db.get(Monitor, monitor_id)
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    db.delete(monitor)
    db.commit()


def _to_monitor_out(monitor: Monitor) -> MonitorOut:
    latest = monitor.checks[0] if monitor.checks else None
    return MonitorOut(
        id=monitor.id,
        url=monitor.url,
        created_at=monitor.created_at,
        latest_check=latest,
    )
