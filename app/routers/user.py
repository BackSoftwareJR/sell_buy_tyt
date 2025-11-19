"""
User-specific endpoints requiring authentication.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Listing
from app.auth import get_current_user, TokenPayload
from app.routers.listings import ListingResponse

router = APIRouter(prefix="/user", tags=["user"])


@router.get(
    "/my-listings",
    response_model=List[ListingResponse],
    summary="Get my listings (authenticated)",
    description="Retrieve all listings for the authenticated user"
)
async def get_my_listings(
    user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all listings for the authenticated user."""
    try:
        query = select(Listing).where(
            Listing.user_id == user.sub
        ).order_by(Listing.created_at.desc())
        
        result = await db.execute(query)
        listings = result.scalars().all()
        
        return listings
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get(
    "/my-listings/{listing_id}",
    response_model=ListingResponse,
    summary="Get my specific listing",
    description="Retrieve a specific listing (must be owned by authenticated user)"
)
async def get_my_listing(
    listing_id: int,
    user: TokenPayload = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific listing owned by the authenticated user."""
    try:
        query = select(Listing).where(
            and_(
                Listing.id == listing_id,
                Listing.user_id == user.sub
            )
        )
        
        result = await db.execute(query)
        listing = result.scalar_one_or_none()
        
        if not listing:
            raise HTTPException(
                status_code=404,
                detail="Listing not found or you don't have permission to view it"
            )
        
        return listing
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get(
    "/profile",
    summary="Get user profile",
    description="Get authenticated user's profile information"
)
async def get_profile(user: TokenPayload = Depends(get_current_user)):
    """Get current user profile from token."""
    return {
        "user_id": user.sub,
        "email": user.email,
        "role": user.role
    }

