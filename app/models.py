"""
SQLAlchemy models for the Sales Service.
"""
from sqlalchemy import (
    Column, Integer, String, Numeric, Boolean, 
    DateTime, Index, Enum as SQLEnum
)
from sqlalchemy.sql import func
from app.database import Base
import enum


class CardCondition(str, enum.Enum):
    """Card condition enumeration."""
    MINT = "MINT"
    NEAR_MINT = "NEAR_MINT"
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    LIGHT_PLAYED = "LIGHT_PLAYED"
    PLAYED = "PLAYED"
    POOR = "POOR"


class Listing(Base):
    """
    Listing model representing a card for sale.
    
    This table is kept in sync with the main database via Redis events.
    """
    __tablename__ = "listings"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # User Information
    user_id = Column(Integer, nullable=False, index=True)
    
    # Card Information
    printing_id = Column(Integer, nullable=False, index=True)
    
    # Sale Details
    price = Column(Numeric(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    condition = Column(
        SQLEnum(CardCondition, name="card_condition"),
        nullable=False,
        default=CardCondition.NEAR_MINT
    )
    is_foil = Column(Boolean, default=False, nullable=False)
    is_signed = Column(Boolean, default=False, nullable=False)
    is_altered = Column(Boolean, default=False, nullable=False)
    is_first_edition = Column(Boolean, default=False, nullable=False)
    
    # Visibility
    is_visible = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Source Information
    source_collection_id = Column(Integer, nullable=True)
    
    # Notes
    notes = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)
    
    # Composite indexes for common queries
    __table_args__ = (
        Index('idx_printing_visible', 'printing_id', 'is_visible', 'is_active'),
        Index('idx_user_visible', 'user_id', 'is_visible', 'is_active'),
        Index('idx_printing_price', 'printing_id', 'price'),
    )
    
    def __repr__(self):
        return f"<Listing(id={self.id}, user_id={self.user_id}, printing_id={self.printing_id}, price={self.price})>"

