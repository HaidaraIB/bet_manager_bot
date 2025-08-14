import sqlalchemy as sa
from models.DB import Base
from models.Country import Country
from models.Language import Language
from models.Currency import Currency
from common.common import format_datetime, now_iso
from sqlalchemy.orm import relationship


class Platform(Base):
    __tablename__ = "platforms"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    name = sa.Column(sa.String, nullable=False, unique=True)
    join_date = sa.Column(sa.DateTime, default=now_iso())

    communities = relationship("Community", back_populates="platform")
    mobicash_accounts = relationship("MobiCashAccount", back_populates="platform")

    def __str__(self):
        return (
            f"<b>تفاصيل المنصة:</b>\n"
            f"الاسم: <code>{self.name}</code>\n"
            f"تاريخ الإضافة:\n<b>{format_datetime(self.join_date)}</b>"
        )

    def __repr__(self):
        return f"Platform(id={self.id}, name={self.name})"


class Community(Base):
    __tablename__ = "communities"

    id = sa.Column(sa.BigInteger, primary_key=True)
    name = sa.Column(sa.String)
    platform_id = sa.Column(sa.Integer, sa.ForeignKey("platforms.id"))
    country = sa.Column(sa.Enum(Country))
    currency = sa.Column(sa.Enum(Currency))
    lang = sa.Column(sa.Enum(Language), default=Language.ENGLISH)
    link_date = sa.Column(sa.DateTime, default=now_iso())

    player_accounts = relationship("PlayerAccount", back_populates="community")
    sessions = relationship("UserSession", back_populates="community")
    platform = relationship("Platform", back_populates="communities")
    create_account_meta_data = relationship(
        "CreateAccountMetaData", uselist=False, back_populates="community"
    )
    community_users = relationship("CommunityUser", back_populates="community")

    def __str__(self):
        return (
            f"<b>تفاصيل المجتمع:</b>\n"
            f"المجموعة: <code>{self.id}</code>\n"
            f"المنصة: <code>{self.platform.name}</code>\n"
            f"اللغة: <code>{self.lang.value}</code>\n"
            f"الدولة: <code>{self.country.value}</code>\n"
            f"العملة: <code>{self.currency.value}</code>\n"
            f"تاريخ الإضافة:\n<b>{format_datetime(self.link_date)}</b>"
        )

    def __repr__(self):
        return f"Community(id={self.id}, name={self.platform_id}, group={self.id})"


class CreateAccountMetaData(Base):
    __tablename__ = "create_account_meta_data"

    community_id = sa.Column(
        sa.Integer, sa.ForeignKey("communities.id"), primary_key=True
    )
    wlcm = sa.Column(sa.String)
    apk = sa.Column(sa.String)
    reg = sa.Column(sa.String)
    pic = sa.Column(sa.String)

    community = relationship("Community", back_populates="create_account_meta_data")


class MobiCashAccount(Base):
    __tablename__ = "mobicash_accounts"

    platform_id = sa.Column(sa.Integer, sa.ForeignKey("platforms.id"), primary_key=True)
    country = sa.Column(sa.String, primary_key=True)

    hash = sa.Column(sa.String)
    id = sa.Column(sa.Integer)
    password = sa.Column(sa.String)

    platform = relationship("Platform", back_populates="mobicash_accounts")
