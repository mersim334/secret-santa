from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    date_of_birth: date


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserRead(UserBase):
    id: int
    # Iz baze (npr. admin@secretsanta.local) — EmailStr odbija neke .local adrese
    email: str
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkerDashboardRead(BaseModel):
    first_name: str
    last_name: str
    email: str
    secret_santa_assignee: str | None = None
    secret_santa_pending_message: str = "Secret Santa još nije generisana."


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str | None = None


class AdminPairRead(BaseModel):
    id: int
    group_id: int
    group_is_active: bool
    giver_id: int
    giver_name: str
    receiver_id: int
    receiver_name: str


class AdminGroupBrief(BaseModel):
    id: int
    is_active: bool
    created_at: datetime
    member_count: int
    member_ids: list[int] = Field(default_factory=list)


class AdminHistoryRound(BaseModel):
    """Jedna završena runda: grupa, datum, kompaktan lanac (npr. AP-BM BM-CD)."""

    group_id: int
    created_at: datetime
    chain: str


class AdminPairHistoryRead(BaseModel):
    groups: list[AdminGroupBrief]
    active_pairs: list[AdminPairRead]
    history_rounds: list[AdminHistoryRound]


class GroupMembersUpdate(BaseModel):
    user_ids: list[int] = Field(default_factory=list)


class GeneratePairsBody(BaseModel):
    group_id: int


class PairReceiverUpdate(BaseModel):
    receiver_id: int


class SaveRoundResult(BaseModel):
    group_id: int
    pairs_created: int
    worker_count: int
    admin_in_draw: bool
