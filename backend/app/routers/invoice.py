from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.constants import STAFF_ROLES
from app.core.dependencies import get_current_user, require_roles
from app.database.session import get_db
from app.models.account import Account
from app.models.user import User
from app.schemas.common import Page
from app.schemas.invoice import InvoiceCreate, InvoiceOut
from app.services import invoice as invoice_service
from app.services import pdf

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.post("", response_model=InvoiceOut, status_code=201)
def charge_fee(data: InvoiceCreate, staff: User = Depends(require_roles(*STAFF_ROLES)),
               db: Session = Depends(get_db)):
    return invoice_service.charge_fee(db, staff, data.account_number, data.description, data.amount)


@router.get("", response_model=Page[InvoiceOut])
def list_invoices(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items, total = invoice_service.list_invoices(db, user, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return invoice_service.get_invoice(db, user, invoice_id)


@router.get("/{invoice_id}/pdf")
def invoice_pdf(invoice_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    invoice = invoice_service.get_invoice(db, user, invoice_id)
    account = db.get(Account, invoice.account_id)
    data = pdf.invoice_pdf(invoice, account.account_number, account.customer.full_name)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={invoice.invoice_number}.pdf"})
