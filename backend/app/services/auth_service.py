from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.models import User
from app.repositories import UserRepository
from app.schemas import LoginRequest, TokenResponse, UserCreate
from app.utils.auth import (
    verify_password, get_password_hash,
    create_access_token, create_refresh_token
)
from app.config.settings import settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def login(self, request: LoginRequest) -> TokenResponse:
        user = await self.user_repo.get_by_username(request.username)
        if not user or not verify_password(request.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(status_code=400, detail="Inactive user account")

        token_data = {"sub": user.username, "is_superuser": user.is_superuser}
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def register(self, data: UserCreate) -> User:
        existing = await self.user_repo.get_by_username(data.username)
        if existing:
            raise HTTPException(status_code=409, detail="Username already registered")
        existing_email = await self.user_repo.get_by_email(data.email)
        if existing_email:
            raise HTTPException(status_code=409, detail="Email already registered")

        user = User(
            username=data.username,
            email=data.email,
            full_name=data.full_name,
            hashed_password=get_password_hash(data.password),
            is_active=data.is_active,
            is_superuser=data.is_superuser,
        )
        return await self.user_repo.create(user)
