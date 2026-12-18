import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.tenant_repo import TenantRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or f"org-{uuid.uuid4().hex[:6]}"


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.tenant_repo = TenantRepository(db)
        self.user_repo = UserRepository(db)

    async def signup(self, data: SignupRequest) -> tuple[User, TokenResponse]:
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        base_slug = _slugify(data.organization_name)
        slug = base_slug
        if await self.tenant_repo.get_by_slug(slug):
            slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

        tenant = await self.tenant_repo.create(name=data.organization_name, slug=slug)
        user = await self.user_repo.create(
            tenant_id=tenant.id,
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role=UserRole.ADMIN,
        )

        tokens = TokenResponse(
            access_token=create_access_token(
                subject=str(user.id),
                tenant_id=str(tenant.id),
                role=user.role.value,
            ),
            refresh_token=create_refresh_token(
                subject=str(user.id),
                tenant_id=str(tenant.id),
                role=user.role.value,
            ),
        )
        return user, tokens

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive.",
            )

        return TokenResponse(
            access_token=create_access_token(
                subject=str(user.id),
                tenant_id=str(user.tenant_id),
                role=user.role.value,
            ),
            refresh_token=create_refresh_token(
                subject=str(user.id),
                tenant_id=str(user.tenant_id),
                role=user.role.value,
            ),
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise ValueError("Invalid token type")
            user_id = uuid.UUID(payload["sub"])
            tenant_id = uuid.UUID(payload["tenant_id"])
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            ) from exc

        user = await self.user_repo.get_by_id(user_id=user_id, tenant_id=tenant_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive.",
            )

        return TokenResponse(
            access_token=create_access_token(
                subject=str(user.id),
                tenant_id=str(user.tenant_id),
                role=user.role.value,
            ),
            refresh_token=create_refresh_token(
                subject=str(user.id),
                tenant_id=str(user.tenant_id),
                role=user.role.value,
            ),
        )
