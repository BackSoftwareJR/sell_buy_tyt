"""
Listings API endpoints for market queries.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime

from app.database import get_db
from app.models import Listing, CardCondition

router = APIRouter(prefix="/market", tags=["market"])


# Pydantic schemas for responses
class ListingResponse(BaseModel):
    """Response schema for a single listing."""
    id: int
    user_id: int
    printing_id: int
    price: Decimal
    quantity: int
    condition: CardCondition
    is_foil: bool
    is_signed: bool
    is_altered: bool
    is_first_edition: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ListingsSummary(BaseModel):
    """Summary response with listings and metadata."""
    total: int
    listings: List[ListingResponse]
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    avg_price: Optional[Decimal] = None


@router.get(
    "/printing/{printing_id}",
    response_model=ListingsSummary,
    summary="Get listings by printing ID",
    description="Retrieve all active listings for a specific card printing"
)
async def get_listings_by_printing(
    printing_id: int,
    condition: Optional[CardCondition] = Query(None, description="Filter by card condition"),
    is_foil: Optional[bool] = Query(None, description="Filter by foil status"),
    min_price: Optional[Decimal] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[Decimal] = Query(None, ge=0, description="Maximum price"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all listings for a specific card printing.
    Results are sorted by price (ascending) by default.
    """
    try:
        # Build query with filters
        query = select(Listing).where(
            and_(
                Listing.printing_id == printing_id,
                Listing.is_visible == True,
                Listing.is_active == True,
                Listing.quantity > 0
            )
        )
        
        # Apply optional filters
        if condition is not None:
            query = query.where(Listing.condition == condition)
        if is_foil is not None:
            query = query.where(Listing.is_foil == is_foil)
        if min_price is not None:
            query = query.where(Listing.price >= min_price)
        if max_price is not None:
            query = query.where(Listing.price <= max_price)
        
        # Order by price
        query = query.order_by(Listing.price.asc())
        
        # Get total count
        from sqlalchemy import func
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        query = query.limit(limit).offset(offset)
        
        # Execute query
        result = await db.execute(query)
        listings = result.scalars().all()
        
        # Calculate statistics
        min_price_val = None
        max_price_val = None
        avg_price_val = None
        
        if listings:
            prices = [listing.price for listing in listings]
            min_price_val = min(prices)
            max_price_val = max(prices)
            avg_price_val = sum(prices) / len(prices)
        
        return ListingsSummary(
            total=total,
            listings=listings,
            min_price=min_price_val,
            max_price=max_price_val,
            avg_price=avg_price_val
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get(
    "/user/{user_id}",
    response_model=List[ListingResponse],
    summary="Get listings by user ID",
    description="Retrieve all active listings for a specific seller"
)
async def get_listings_by_user(
    user_id: int,
    is_active: bool = Query(True, description="Filter by active status"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all listings for a specific user/seller.
    Results are sorted by creation date (most recent first).
    """
    try:
        query = select(Listing).where(
            and_(
                Listing.user_id == user_id,
                Listing.is_visible == True,
                Listing.is_active == is_active
            )
        ).order_by(Listing.created_at.desc()).limit(limit).offset(offset)
        
        result = await db.execute(query)
        listings = result.scalars().all()
        
        return listings
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get(
    "/listing/{listing_id}",
    response_model=ListingResponse,
    summary="Get single listing by ID",
    description="Retrieve details of a specific listing"
)
async def get_listing_by_id(
    listing_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a single listing by its ID."""
    try:
        query = select(Listing).where(Listing.id == listing_id)
        result = await db.execute(query)
        listing = result.scalar_one_or_none()
        
        if not listing:
            raise HTTPException(status_code=404, detail="Listing not found")
        
        return listing
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get(
    "/health",
    summary="Health check",
    description="Check if the service is healthy"
)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint."""
    try:
        # Test database connection
        await db.execute(select(1))
        return {"status": "healthy", "service": "sales"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

