import sqlalchemy as sa
from models.DB import Base
from models.Language import Language
from sqlalchemy.orm import relationship


class User(Base):
    __tablename__ = "users"

    user_id = sa.Column(sa.BigInteger, primary_key=True)
    username = sa.Column(sa.String)
    name = sa.Column(sa.String)
    lang = sa.Column(sa.Enum(Language), default=Language.ARABIC)
    is_banned = sa.Column(sa.Boolean, default=0)
    is_admin = sa.Column(sa.Boolean, default=0)

    player_accounts = relationship("PlayerAccount", back_populates="user")
    sessions = relationship("UserSession", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")
    community_users = relationship("CommunityUser", back_populates="user")

    def __repr__(self):
        return f"User(user_id={self.user_id}, username={self.username}, name={self.name}, is_admin={bool(self.is_admin)}, is_banned={bool(self.is_banned)}"


class CommunityUser(Base):
    __tablename__ = "community_users"

    community_id = sa.Column(sa.BigInteger, sa.ForeignKey("communities.id"), primary_key=True)
    user_id = sa.Column(sa.BigInteger, sa.ForeignKey("users.user_id"), primary_key=True)

    community = relationship("Community", back_populates="community_users")
    user = relationship("User", back_populates="community_users")
