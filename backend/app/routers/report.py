from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.constants import STAFF_ROLES
from app.core.dependencies import require_roles
from app.database.session import get_db
from app.models.user import User
from app.services import report as report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/summary")
def summary(period: Literal["daily", "weekly", "monthly"] = "daily",
            staff: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    return report_service.summary(db, period)


@router.get("/transactions.csv")
def export_csv(date_from: date | None = None, date_to: date | None = None,
               staff: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    csv_text = report_service.transactions_csv(db, date_from, date_to)
    return Response(csv_text, media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=transactions.csv"})
