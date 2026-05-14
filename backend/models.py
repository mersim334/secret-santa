from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, UniqueConstraint, false, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    date_of_birth: Mapped[date] = mapped_column(Date)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    santa_groups_created: Mapped[list["SantaGroup"]] = relationship(
        back_populates="creator",
        foreign_keys="SantaGroup.created_by",
    )
    santa_pairs_as_giver: Mapped[list["SantaPair"]] = relationship(
        back_populates="giver",
        foreign_keys="SantaPair.giver_id",
    )
    santa_pairs_as_receiver: Mapped[list["SantaPair"]] = relationship(
        back_populates="receiver",
        foreign_keys="SantaPair.receiver_id",
    )
    group_memberships: Mapped[list["SantaMembership"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class SantaGroup(Base):
    __tablename__ = "santa_groups"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    creator: Mapped["User"] = relationship(
        back_populates="santa_groups_created",
        foreign_keys=[created_by],
    )
    members: Mapped[list["SantaMembership"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    pairs: Mapped[list["SantaPair"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )


class SantaMembership(Base):
    __tablename__ = "santa_memberships"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_santa_membership_group_user"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("santa_groups.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    group: Mapped["SantaGroup"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="group_memberships")


class SantaPair(Base):
    __tablename__ = "santa_pairs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("santa_groups.id"))
    giver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    receiver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    group: Mapped["SantaGroup"] = relationship(back_populates="pairs")
    giver: Mapped["User"] = relationship(
        back_populates="santa_pairs_as_giver",
        foreign_keys=[giver_id],
    )
    receiver: Mapped["User"] = relationship(
        back_populates="santa_pairs_as_receiver",
        foreign_keys=[receiver_id],
    )
