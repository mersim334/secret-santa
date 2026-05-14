from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.database import get_db
from backend.models import SantaGroup, SantaPair, User
from backend.schemas import WorkerDashboardRead

router = APIRouter()


@router.get("/my-pair", response_model=WorkerDashboardRead)
def my_pair(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SantaPair, User)
        .join(SantaGroup, SantaPair.group_id == SantaGroup.id)
        .join(User, SantaPair.receiver_id == User.id)
        .filter(SantaPair.giver_id == current.id, SantaGroup.is_active.is_(True))
        .order_by(SantaPair.id)
        .all()
    )
    if not rows:
        return WorkerDashboardRead(
            first_name=current.first_name,
            last_name=current.last_name,
            email=current.email,
            secret_santa_assignee=None,
        )
    parts = []
    seen: set[int] = set()
    for _pair, receiver in rows:
        if receiver.id in seen:
            continue
        seen.add(receiver.id)
        parts.append(f"{receiver.first_name} {receiver.last_name}".strip())
    assignee = " · ".join(parts) if parts else None
    return WorkerDashboardRead(
        first_name=current.first_name,
        last_name=current.last_name,
        email=current.email,
        secret_santa_assignee=assignee,
    )
