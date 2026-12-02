from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def log_action(db: Session, user_id: int | None, action: str, details: str | None = None) -> None:
    """Adds an audit record. The caller commits it together with its own work."""
    db.add(AuditLog(user_id=user_id, action=action, details=details))
