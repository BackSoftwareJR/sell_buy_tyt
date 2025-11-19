"""
JWT Authentication middleware using RS256.
Verifies tokens using public key.
"""
import jwt
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from app.config import get_settings

settings = get_settings()
security = HTTPBearer(auto_error=False)


class TokenPayload(BaseModel):
    """JWT token payload schema."""
    sub: int  # user_id
    email: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None


class AuthService:
    """Service for JWT authentication."""
    
    def __init__(self):
        self.public_key = self._load_public_key()
        self.algorithm = settings.AUTH_ALGORITHM
    
    def _load_public_key(self) -> str:
        """Load RSA public key from file."""
        try:
            with open(settings.AUTH_PUBLIC_KEY_PATH, 'r') as f:
                return f.read()
        except FileNotFoundError:
            raise RuntimeError(f"Public key not found at {settings.AUTH_PUBLIC_KEY_PATH}")
        except Exception as e:
            raise RuntimeError(f"Error loading public key: {e}")
    
    def verify_token(self, token: str) -> TokenPayload:
        """
        Verify JWT token and return payload.
        
        Raises:
            HTTPException: If token is invalid or expired
        """
        try:
            payload = jwt.decode(
                token,
                self.public_key,
                algorithms=[self.algorithm],
                options={"verify_signature": True, "verify_exp": True}
            )
            return TokenPayload(**payload)
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.InvalidTokenError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Authentication error: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )


# Global auth service instance
auth_service = AuthService()


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> TokenPayload:
    """
    Dependency to get current authenticated user.
    
    Usage:
        @router.get("/protected")
        async def protected_route(user: TokenPayload = Depends(get_current_user)):
            return {"user_id": user.sub}
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return auth_service.verify_token(credentials.credentials)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[TokenPayload]:
    """
    Optional authentication dependency.
    Returns None if no token provided, otherwise verifies it.
    
    Usage:
        @router.get("/public-or-private")
        async def route(user: Optional[TokenPayload] = Depends(get_current_user_optional)):
            if user:
                return {"message": f"Hello user {user.sub}"}
            return {"message": "Hello guest"}
    """
    if credentials is None:
        return None
    
    return auth_service.verify_token(credentials.credentials)

