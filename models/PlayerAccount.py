from models.DB import Base
import sqlalchemy as sa
from sqlalchemy.orm import relationship


class PlayerAccount(Base):
    __tablename__ = "player_accounts"

    account_number = sa.Column(sa.String, primary_key=True)
    user_id = sa.Column(sa.BigInteger, sa.ForeignKey("users.user_id"))
    community_id = sa.Column(sa.BigInteger, sa.ForeignKey("communities.id"))
    registration_date = sa.Column(sa.DateTime)

    user = relationship("User", back_populates="player_accounts")
    community = relationship("Community", back_populates="player_accounts")
    transactions = relationship("Transaction", back_populates="player_account")
