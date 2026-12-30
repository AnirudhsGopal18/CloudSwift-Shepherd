from datetime import UTC, datetime, timedelta
from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from alembic import command
from app.core.db import Base
from app.models.db import ActivitySpan, Device, Employee, Report, Shift, ShiftEvent


def test_alembic_upgrade_creates_all_tables(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_migrate.db"
    monkeypatch.setenv("SHEPHERD_DATABASE_URL", f"sqlite:///{db_file}")

    from app.config import get_settings

    get_settings.cache_clear()
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    command.upgrade(cfg, "head")
    get_settings.cache_clear()

    engine = create_engine(f"sqlite:///{db_file}")
    tables = set(inspect(engine).get_table_names())
    assert {
        "employees",
        "devices",
        "shifts",
        "shift_events",
        "activity_spans",
        "reports",
    }.issubset(tables)


def test_save_and_read_core_models():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    now = datetime.now(UTC)
    later = now + timedelta(minutes=15)

    with Session(engine) as session:
        emp = Employee(email="anirudh@cloudswift.test", name="Anirudh", role="employee")
        session.add(emp)
        session.flush()

        device = Device(
            employee_id=emp.id,
            hostname="WIN-LAPTOP-01",
            app_version="0.1.0",
            last_seen_at=now,
            consented_at=now,
        )
        shift = Shift(employee_id=emp.id, started_at=now, status="active")
        session.add_all([device, shift])
        session.flush()

        event = ShiftEvent(employee_id=emp.id, shift_id=shift.id, at=now, type="shift_start")
        span = ActivitySpan(
            employee_id=emp.id,
            shift_id=shift.id,
            started_at=now,
            ended_at=later,
            state="active",
            app="Code.exe",
        )
        report = Report(
            employee_id=emp.id,
            period_start=now,
            period_end=later,
            summary={"active_seconds": 900},
        )
        session.add_all([event, span, report])
        session.commit()

        saved_emp = session.scalar(
            select(Employee).where(Employee.email == "anirudh@cloudswift.test")
        )
        assert saved_emp is not None
        assert saved_emp.name == "Anirudh"

        saved_device = session.scalar(select(Device).where(Device.employee_id == saved_emp.id))
        assert saved_device is not None
        assert saved_device.app_version == "0.1.0"

        saved_span = session.scalar(select(ActivitySpan).where(ActivitySpan.shift_id == shift.id))
        assert saved_span is not None
        assert saved_span.app == "Code.exe"

        saved_report = session.scalar(select(Report).where(Report.employee_id == saved_emp.id))
        assert saved_report is not None
        assert saved_report.summary["active_seconds"] == 900
