"""
Database models and initialization
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import BigInteger, String, Numeric, Boolean, DateTime, Enum as SQLEnum, JSON
from datetime import datetime
from decimal import Decimal
from typing import Optional
import enum

from src.config import settings


class Base(DeclarativeBase):
    pass


class BetResult(str, enum.Enum):
    PENDING = "pending"
    WIN = "win"
    LOSE = "lose"
    CANCELLED = "cancelled"


class TransactionType(str, enum.Enum):
    DEPOSIT = "deposit"
    WITHDRAW = "withdraw"
    PAYOUT = "payout"
    FEE = "fee"


class TransactionStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user ID
    username: Mapped[Optional[str]] = mapped_column(String(255))
    wallet_address: Mapped[Optional[str]] = mapped_column(String(255))
    banned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Balance(Base):
    __tablename__ = "balances"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    currency: Mapped[str] = mapped_column(String(10), default="TON")
    available: Mapped[Decimal] = mapped_column(Numeric(30, 9), default=Decimal("0"))
    locked: Mapped[Decimal] = mapped_column(Numeric(30, 9), default=Decimal("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Bet(Base):
    __tablename__ = "bets"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    game: Mapped[str] = mapped_column(String(50))
    params: Mapped[dict] = mapped_column(JSON)
    stake: Mapped[Decimal] = mapped_column(Numeric(30, 9))
    outcome: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    result: Mapped[str] = mapped_column(SQLEnum(BetResult), default=BetResult.PENDING)
    payout: Mapped[Optional[Decimal]] = mapped_column(Numeric(30, 9), nullable=True)
    tx_hash_onchain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class Transaction(Base):
    __tablename__ = "transactions"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    type: Mapped[str] = mapped_column(SQLEnum(TransactionType))
    amount: Mapped[Decimal] = mapped_column(Numeric(30, 9))
    status: Mapped[str] = mapped_column(SQLEnum(TransactionStatus), default=TransactionStatus.PENDING)
    wallet_tx_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# Database engine and session
engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Initialize database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """Get database session"""
    async with async_session_maker() as session:
        yield session
