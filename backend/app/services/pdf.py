"""Simple PDF files (statement and receipt) made with reportlab."""
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BLUE = colors.HexColor("#1d4ed8")
styles = getSampleStyleSheet()


def _table(rows, widths=None):
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLUE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    return table


def _build(story) -> bytes:
    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4).build(story)
    return buffer.getvalue()


def statement_pdf(statement) -> bytes:
    story = [Paragraph("iBank - Account Statement", styles["Title"]),
             Paragraph(f"Account: {statement.account_number} | Customer: {statement.customer_name}", styles["Normal"]),
             Paragraph(f"Period: {statement.date_from or 'start'} to {statement.date_to or 'today'}", styles["Normal"]),
             Paragraph(f"Opening: {statement.opening_balance} | Credits: {statement.total_credits} | "
                       f"Debits: {statement.total_debits} | Closing: {statement.closing_balance}", styles["Normal"]),
             Spacer(1, 12)]
    rows = [["Date", "Reference", "Type", "Description", "In/Out", "Amount", "Balance"]]
    for t in statement.items:
        rows.append([f"{t.created_at:%Y-%m-%d %H:%M}", t.reference, t.transaction_type,
                     (t.description or "")[:30], t.direction, str(t.amount), str(t.balance_after)])
    story.append(_table(rows))
    return _build(story)


def receipt_pdf(tx, account_number: str, customer_name: str) -> bytes:
    rows = [["Field", "Value"], ["Reference", tx.reference], ["Date", f"{tx.created_at:%Y-%m-%d %H:%M:%S} UTC"],
            ["Type", tx.transaction_type], ["Account", account_number], ["Customer", customer_name],
            ["Amount", str(tx.amount)], ["Direction", tx.direction], ["Balance after", str(tx.balance_after)],
            ["Description", tx.description or "-"]]
    return _build([Paragraph("iBank - Transaction Receipt", styles["Title"]), Spacer(1, 12), _table(rows, [120, 300])])


def invoice_pdf(invoice, account_number: str, customer_name: str) -> bytes:
    rows = [["Field", "Value"], ["Invoice no.", invoice.invoice_number], ["Date", f"{invoice.created_at:%Y-%m-%d}"],
            ["Customer", customer_name], ["Account", account_number], ["Description", invoice.description],
            ["Amount", str(invoice.amount)], ["Status", invoice.status]]
    return _build([Paragraph("iBank - Service Charge Invoice", styles["Title"]), Spacer(1, 12), _table(rows, [120, 300])])
