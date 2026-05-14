import random

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.auth import require_admin
from backend.database import get_db
from backend.models import SantaGroup, SantaMembership, SantaPair, User
from backend.schemas import (
    AdminGroupBrief,
    AdminHistoryRound,
    AdminPairHistoryRead,
    AdminPairRead,
    GeneratePairsBody,
    GroupMembersUpdate,
    PairReceiverUpdate,
    SaveRoundResult,
    UserRead,
)

router = APIRouter()


def _circular_gift_pairs(user_ids: list[int]) -> list[tuple[int, int]] | None:
    """Permutacija članova, zatim krug: svaki daje sledećem u ringu, poslednji prvom. Nikad sam sebi."""
    if len(user_ids) < 2:
        return None
    ring = user_ids[:]
    random.shuffle(ring)
    n = len(ring)
    return [(ring[i], ring[(i + 1) % n]) for i in range(n)]


def _draw_participant_pool(
    db: Session, member_user_ids: list[int], acting_admin: User
) -> tuple[list[int], int]:
    """Ulaz: članovi grupe. Za žreb računa samo radnike (is_admin=False). Parno—samo radnici; neparno—+ admin koji žreba."""
    users = {u.id: u for u in db.query(User).filter(User.id.in_(member_user_ids)).all()}
    worker_ids = [uid for uid in member_user_ids if not users[uid].is_admin]
    n_w = len(worker_ids)
    if n_w < 2:
        return ([], n_w)
    if n_w % 2 == 0:
        return (worker_ids, n_w)
    pool = list(worker_ids)
    if acting_admin.id not in pool:
        pool.append(acting_admin.id)
    return (pool, n_w)


def _person_tag(user: User) -> str:
    """Jedno slovo (ime) za kompaktan prikaz tipa A-B B-C."""
    fn = (user.first_name or "").strip()
    return fn[0].upper() if fn else "?"


def _chain_from_pairs(pairs: list[SantaPair], user_by_id: dict[int, User]) -> str:
    """Lanac kao 'A-B B-C …' (po jedno slovo od imena učesnika)."""
    if not pairs:
        return ""
    giver_to_receiver = {p.giver_id: p.receiver_id for p in pairs}
    start = min(giver_to_receiver.keys())
    cur = start
    segments: list[str] = []
    for _ in range(len(giver_to_receiver)):
        nxt = giver_to_receiver[cur]
        t0 = _person_tag(user_by_id[cur])
        t1 = _person_tag(user_by_id[nxt])
        segments.append(f"{t0}-{t1}")
        cur = nxt
    return " ".join(segments)


def _history_rounds_for_admin(db: Session) -> list[AdminHistoryRound]:
    out: list[AdminHistoryRound] = []
    for g in (
        db.query(SantaGroup)
        .filter(SantaGroup.is_active.is_(False))
        .order_by(SantaGroup.id.asc())
        .all()
    ):
        pairs = db.query(SantaPair).filter(SantaPair.group_id == g.id).all()
        if not pairs:
            continue
        uids: set[int] = set()
        for p in pairs:
            uids.add(p.giver_id)
            uids.add(p.receiver_id)
        user_by_id = {
            u.id: u for u in db.query(User).filter(User.id.in_(uids)).all()
        }
        out.append(
            AdminHistoryRound(
                group_id=g.id,
                created_at=g.created_at,
                chain=_chain_from_pairs(pairs, user_by_id),
            )
        )
    return out


def _pair_to_read(p: SantaPair) -> AdminPairRead:
    return AdminPairRead(
        id=p.id,
        group_id=p.group_id,
        group_is_active=p.group.is_active,
        giver_id=p.giver_id,
        giver_name=f"{p.giver.first_name} {p.giver.last_name}".strip(),
        receiver_id=p.receiver_id,
        receiver_name=f"{p.receiver.first_name} {p.receiver.last_name}".strip(),
    )


def _pairs_for_admin(db: Session, group_active: bool) -> list[AdminPairRead]:
    q = (
        db.query(SantaPair)
        .options(
            joinedload(SantaPair.giver),
            joinedload(SantaPair.receiver),
            joinedload(SantaPair.group),
        )
        .join(SantaGroup, SantaPair.group_id == SantaGroup.id)
        .filter(SantaGroup.is_active.is_(group_active))
    )
    return [_pair_to_read(p) for p in q.order_by(SantaPair.id).all()]


@router.get("/users", response_model=list[UserRead])
def admin_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id).all()


@router.get("/pair-history", response_model=AdminPairHistoryRead)
def pair_history(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    groups_out: list[AdminGroupBrief] = []
    for g in db.query(SantaGroup).order_by(SantaGroup.id).all():
        mems = db.query(SantaMembership).filter(SantaMembership.group_id == g.id).all()
        groups_out.append(
            AdminGroupBrief(
                id=g.id,
                is_active=g.is_active,
                created_at=g.created_at,
                member_count=len(mems),
                member_ids=sorted(m.user_id for m in mems),
            )
        )
    return AdminPairHistoryRead(
        groups=groups_out,
        active_pairs=_pairs_for_admin(db, True),
        history_rounds=_history_rounds_for_admin(db),
    )


@router.get("/groups/{group_id}/pairs", response_model=list[AdminPairRead])
def list_group_pairs(
    group_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    g = db.query(SantaGroup).filter(SantaGroup.id == group_id).first()
    if not g:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grupa ne postoji")
    q = (
        db.query(SantaPair)
        .options(
            joinedload(SantaPair.giver),
            joinedload(SantaPair.receiver),
            joinedload(SantaPair.group),
        )
        .filter(SantaPair.group_id == group_id)
        .order_by(SantaPair.id)
    )
    return [_pair_to_read(p) for p in q.all()]


@router.put("/pair/{pair_id}", response_model=AdminPairRead)
def update_pair_receiver(
    pair_id: int,
    payload: PairReceiverUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    p = (
        db.query(SantaPair)
        .options(
            joinedload(SantaPair.giver),
            joinedload(SantaPair.receiver),
            joinedload(SantaPair.group),
        )
        .filter(SantaPair.id == pair_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Par ne postoji")
    if payload.receiver_id == p.giver_id:
        raise HTTPException(
            status_code=400,
            detail="Niko ne može biti sam svoj Secret Santa.",
        )
    receiver_user = db.query(User).filter(User.id == payload.receiver_id).first()
    if not receiver_user:
        raise HTTPException(status_code=400, detail="Primalac (korisnik) ne postoji")

    group_pairs = db.query(SantaPair).filter(SantaPair.group_id == p.group_id).all()
    pool: set[int] = set()
    for gp in group_pairs:
        pool.add(gp.giver_id)
        pool.add(gp.receiver_id)
    if payload.receiver_id not in pool:
        raise HTTPException(
            status_code=400,
            detail="Primalac mora biti učesnik ove runde (postojeći davalac ili primalac).",
        )
    for gp in group_pairs:
        if gp.id != pair_id and gp.receiver_id == payload.receiver_id:
            raise HTTPException(
                status_code=400,
                detail="Svaki učesnik može biti primalac samo jednom (nema duplikata).",
            )

    p.receiver_id = payload.receiver_id
    db.commit()
    p2 = (
        db.query(SantaPair)
        .options(
            joinedload(SantaPair.giver),
            joinedload(SantaPair.receiver),
            joinedload(SantaPair.group),
        )
        .filter(SantaPair.id == pair_id)
        .one()
    )
    return _pair_to_read(p2)


@router.post("/save-pairs", response_model=SaveRoundResult)
def save_pairs(
    payload: GroupMembersUpdate,
    acting_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    uids = list(dict.fromkeys(payload.user_ids))
    if len(uids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Označite najmanje dva učesnika u grupi.",
        )
    for uid in uids:
        if not db.query(User).filter(User.id == uid).first():
            raise HTTPException(status_code=400, detail=f"Korisnik id={uid} ne postoji")
    user_rows = db.query(User).filter(User.id.in_(uids)).all()
    if len(user_rows) != len(uids):
        raise HTTPException(status_code=400, detail="Neki korisnik ne postoji")

    try:
        for old in db.query(SantaGroup).filter(SantaGroup.is_active.is_(True)).all():
            old.is_active = False
        new_g = SantaGroup(created_by=acting_admin.id, is_active=True)
        db.add(new_g)
        db.flush()
        for uid in uids:
            db.add(SantaMembership(group_id=new_g.id, user_id=uid))
        db.flush()
        pool, worker_count = _draw_participant_pool(db, uids, acting_admin)
        pairs = _circular_gift_pairs(pool)
        if pairs is None:
            raise ValueError(
                "Potrebno su najmanje dva radnika (ne-admin) među označenim korisnicima.",
            )
        for giver_id, receiver_id in pairs:
            db.add(SantaPair(group_id=new_g.id, giver_id=giver_id, receiver_id=receiver_id))
        db.commit()
        db.refresh(new_g)
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    admin_joined = worker_count % 2 == 1
    return SaveRoundResult(
        group_id=new_g.id,
        pairs_created=len(pairs),
        worker_count=worker_count,
        admin_in_draw=admin_joined,
    )


@router.post("/generate-pairs", response_model=SaveRoundResult)
def generate_pairs(
    payload: GeneratePairsBody,
    acting_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Nova aktivna grupa: članovi kao u `group_id` iz tela, novi žreb (kao save-pairs, bez menjanja liste članova)."""
    source_id = payload.group_id
    g = db.query(SantaGroup).filter(SantaGroup.id == source_id).first()
    if not g:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grupa ne postoji")
    members = (
        db.query(SantaMembership)
        .filter(SantaMembership.group_id == source_id)
        .order_by(SantaMembership.user_id)
        .all()
    )
    member_user_ids = [m.user_id for m in members]
    if len(member_user_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="U grupi moraju biti bar dva člana.",
        )
    user_rows = db.query(User).filter(User.id.in_(member_user_ids)).all()
    if len(user_rows) != len(set(member_user_ids)):
        raise HTTPException(status_code=400, detail="Neki korisnik iz članstva ne postoji")

    try:
        for old in db.query(SantaGroup).filter(SantaGroup.is_active.is_(True)).all():
            old.is_active = False
        new_g = SantaGroup(created_by=acting_admin.id, is_active=True)
        db.add(new_g)
        db.flush()
        for uid in member_user_ids:
            db.add(SantaMembership(group_id=new_g.id, user_id=uid))
        db.flush()
        pool, worker_count = _draw_participant_pool(db, member_user_ids, acting_admin)
        pairs = _circular_gift_pairs(pool)
        if pairs is None:
            raise ValueError(
                "Potrebno su najmanje dva radnika (člana koji nisu admin) u grupi za žreb",
            )
        for giver_id, receiver_id in pairs:
            db.add(SantaPair(group_id=new_g.id, giver_id=giver_id, receiver_id=receiver_id))
        db.commit()
        db.refresh(new_g)
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    admin_joined = worker_count % 2 == 1
    return SaveRoundResult(
        group_id=new_g.id,
        pairs_created=len(pairs),
        worker_count=worker_count,
        admin_in_draw=admin_joined,
    )


@router.post("/active-group/{group_id}", status_code=status.HTTP_200_OK)
def set_active_group(
    group_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    g = db.query(SantaGroup).filter(SantaGroup.id == group_id).first()
    if not g:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grupa ne postoji")
    for old in db.query(SantaGroup).filter(SantaGroup.is_active.is_(True)).all():
        old.is_active = False
    g.is_active = True
    db.commit()
    db.refresh(g)
    return {"ok": True, "group_id": g.id, "is_active": g.is_active}
