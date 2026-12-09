from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
import uuid

from database.connection import get_db
from database.models import User, UserRole, APIKey
from auth.auth_handler import (
    get_password_hash, authenticate_user, create_access_token,
    get_current_user, get_user_by_email
)
from utils.encryption import encrypt_key, decrypt_key
from utils.rate_limiter import limiter

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# --- Request Models ---
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_not_blank(cls, v: str) -> str:
        if len(v.strip()) < 8:
            raise ValueError("Password must contain at least 8 non-whitespace characters")
        return v

class APIKeyRequest(BaseModel):
    provider: str
    api_key: str

# --- Response Models ---
class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    role: str

class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserProfile

class ProfileResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    created_at: str

class APIKeyItem(BaseModel):
    id: str
    provider: str
    created_at: str

class GenericMessageResponse(BaseModel):
    message: str
    provider: Optional[str] = None


@router.post("/register", status_code=201, response_model=AuthResponse)
@limiter.limit("30/minute")
def register(request: Request, data: RegisterRequest, db: Session = Depends(get_db)):
    normalized_email = data.email.strip().lower()
    existing = get_user_by_email(db, normalized_email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        id=uuid.uuid4(),
        name=data.name.strip(),
        email=normalized_email,
        hashed_password=get_password_hash(data.password),
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id)})
    
    return AuthResponse(
        access_token=token,
        token_type="bearer",
        user=UserProfile(id=str(user.id), name=user.name, email=user.email, role=user.role.value if hasattr(user.role, 'value') else user.role)
    )

@router.post("/login", response_model=AuthResponse)
@limiter.limit("30/minute")
async def login(request: Request, db: Session = Depends(get_db)):
    content_type = request.headers.get("content-type", "").lower()
    username = None
    password = None

    if "application/json" in content_type:
        try:
            body = await request.json()
            username = body.get("username") or body.get("email")
            password = body.get("password")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
    else:
        try:
            form = await request.form()
            username = form.get("username") or form.get("email")
            password = form.get("password")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid form payload")

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email/username and password are required"
        )

    user = authenticate_user(db, str(username).strip(), str(password))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": str(user.id)})
    
    return AuthResponse(
        access_token=token,
        token_type="bearer",
        user=UserProfile(id=str(user.id), name=user.name, email=user.email, role=user.role.value if hasattr(user.role, 'value') else user.role)
    )

@router.get("/me", response_model=ProfileResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    return ProfileResponse(
        id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value if hasattr(current_user.role, 'value') else current_user.role,
        created_at=current_user.created_at.isoformat()
    )

@router.post("/api-keys", status_code=201, response_model=GenericMessageResponse)
def save_api_key(data: APIKeyRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from providers.llm.factory import validate_llm_provider
    try:
        provider_norm = validate_llm_provider(data.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    existing = db.query(APIKey).filter(APIKey.user_id == current_user.id, APIKey.provider == provider_norm).first()
    if existing:
        existing.is_active = False
    api_key = APIKey(
        id=uuid.uuid4(),
        user_id=current_user.id,
        provider=provider_norm,
        encrypted_key=encrypt_key(data.api_key),
        is_active=True,
    )
    db.add(api_key)
    db.commit()
    return GenericMessageResponse(message=f"{provider_norm} API key saved successfully", provider=provider_norm)

@router.get("/api-keys", response_model=List[APIKeyItem])
def list_api_keys(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    keys = db.query(APIKey).filter(APIKey.user_id == current_user.id, APIKey.is_active == True).all()
    return [APIKeyItem(id=str(k.id), provider=k.provider, created_at=k.created_at.isoformat()) for k in keys]

@router.delete("/api-keys/{provider}", response_model=GenericMessageResponse)
def delete_api_key(provider: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    key = db.query(APIKey).filter(APIKey.user_id == current_user.id, APIKey.provider == provider).first()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    db.delete(key)
    db.commit()
    return GenericMessageResponse(message=f"{provider} API key deleted")
