import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.config.database import get_db
from app.schemas import (
    TenantCreate, TenantUpdate, TenantResponse, TenantListResponse,
    MessageResponse, NamespaceResponse, LoadBalancerResponse,
)
from app.services import TenantService
from app.services.f5_client import F5ApiClient
from app.utils.dependencies import get_current_user, get_current_superuser
from app.models import User
from typing import List

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.get("", response_model=TenantListResponse)
async def list_tenants(
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    service = TenantService(db)
    return await service.list_tenants(page=page, page_size=page_size)


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    service = TenantService(db)
    return await service.get_tenant(tenant_id)


@router.post("", response_model=TenantResponse, status_code=201)
async def create_tenant(
    data: TenantCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superuser),
):
    """Create a new tenant. Superuser only."""
    service = TenantService(db)
    return await service.create_tenant(data)


@router.patch("/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: uuid.UUID,
    data: TenantUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superuser),
):
    """Update tenant. Superuser only."""
    service = TenantService(db)
    return await service.update_tenant(tenant_id, data)


@router.delete("/{tenant_id}", response_model=MessageResponse)
async def delete_tenant(
    tenant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superuser),
):
    """Delete tenant. Superuser only."""
    service = TenantService(db)
    await service.delete_tenant(tenant_id)
    return MessageResponse(message="Tenant deleted successfully")


# ── F5 resource endpoints scoped to a tenant ──────────────────────────────────

@router.get("/{tenant_id}/namespaces", response_model=List[NamespaceResponse])
async def get_namespaces(
    tenant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Fetch available namespaces from F5 for this tenant."""
    service = TenantService(db)
    token, base_url = await service.get_tenant_token(tenant_id)
    async with F5ApiClient(token, base_url) as client:
        return await client.get_namespaces()


@router.get("/{tenant_id}/namespaces/{namespace}/load-balancers", response_model=List[LoadBalancerResponse])
async def get_load_balancers(
    tenant_id: uuid.UUID,
    namespace: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Fetch load balancers for a namespace from F5."""
    service = TenantService(db)
    token, base_url = await service.get_tenant_token(tenant_id)
    async with F5ApiClient(token, base_url) as client:
        return await client.get_load_balancers(namespace)
