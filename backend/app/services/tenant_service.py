import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.models import Tenant
from app.repositories import TenantRepository
from app.schemas import TenantCreate, TenantUpdate, TenantResponse, TenantListResponse


class TenantService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = TenantRepository(db)

    async def list_tenants(self, page: int = 1, page_size: int = 50) -> TenantListResponse:
        skip = (page - 1) * page_size
        tenants, total = await self.repo.list_tenants(skip=skip, limit=page_size)
        return TenantListResponse(
            items=[TenantResponse.model_validate(t) for t in tenants],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_tenant(self, tenant_id: uuid.UUID) -> TenantResponse:
        tenant = await self.repo.get_by_id(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        return TenantResponse.model_validate(tenant)

    async def create_tenant(self, data: TenantCreate) -> TenantResponse:
        existing = await self.repo.get_by_name(data.name)
        if existing:
            raise HTTPException(status_code=409, detail="Tenant name already exists")
        tenant = Tenant(
            name=data.name,
            api_token=data.api_token,
            description=data.description,
            f5_base_url=data.f5_base_url,
            status=data.status.value if data.status else "active",
        )
        tenant = await self.repo.create(tenant)
        return TenantResponse.model_validate(tenant)

    async def update_tenant(self, tenant_id: uuid.UUID, data: TenantUpdate) -> TenantResponse:
        tenant = await self.repo.get_by_id(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")

        if data.name is not None:
            tenant.name = data.name
        if data.description is not None:
            tenant.description = data.description
        if data.f5_base_url is not None:
            tenant.f5_base_url = data.f5_base_url
        if data.status is not None:
            tenant.status = data.status.value if hasattr(data.status, 'value') else data.status
        if data.api_token is not None:
            tenant.api_token = data.api_token

        tenant = await self.repo.update(tenant)
        return TenantResponse.model_validate(tenant)

    async def delete_tenant(self, tenant_id: uuid.UUID) -> None:
        tenant = await self.repo.get_by_id(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        await self.repo.delete(tenant)

    async def get_tenant_token(self, tenant_id: uuid.UUID) -> str:
        """Internal use only - returns raw token for F5 API calls."""
        tenant = await self.repo.get_by_id(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        if not tenant.api_token:
            raise HTTPException(status_code=400, detail="Tenant has no API token configured")
        return tenant.api_token, tenant.f5_base_url