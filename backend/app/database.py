from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, create_engine, func
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Lead(Base):
    __tablename__ = "leads"

    phone = Column(String, primary_key=True)
    status = Column(String, default="open", nullable=False)  # open | payment_pending | paid
    plan = Column(String, nullable=True)
    payment_link = Column(Text, nullable=True)
    ai_enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    messages = relationship(
        "Message",
        back_populates="lead",
        order_by="Message.id",
        cascade="all, delete-orphan",
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String, ForeignKey("leads.phone", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String, nullable=False)  # customer | ai | human
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    lead = relationship("Lead", back_populates="messages")


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(String, primary_key=True)
    phone = Column(String, ForeignKey("leads.phone", ondelete="CASCADE"), nullable=False, index=True)
    plan = Column(String, nullable=False)
    paid = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())