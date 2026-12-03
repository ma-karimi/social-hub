from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from social_hub.api.deps import SessionDep, TenantContextDep
from social_hub.application.services.instagram_connect import ConnectError, InstagramConnectService
from social_hub.config import get_settings

router = APIRouter(tags=["Instagram connection"])
PRIVATE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


class ConnectRequest(BaseModel):
    platform: Literal["instagram"]
    return_url: str = Field(max_length=2048)


class ConnectStarted(BaseModel):
    connect_token: str
    authorize_url: str
    status: Literal["authorizing"]
    expires_at: datetime


class ConnectStatus(BaseModel):
    status: Literal["authorizing", "completed", "failed", "expired"]
    expires_at: datetime
    account_id: UUID | None = None
    username: str | None = None
    error_code: str | None = None


def get_connect_service(request: Request, session: SessionDep) -> InstagramConnectService:
    return InstagramConnectService(session, get_settings(), request.app.state.container.encryptor)


ConnectService = Annotated[InstagramConnectService, Depends(get_connect_service)]


async def connect_error_handler(_request: Request, exc: ConnectError) -> JSONResponse:
    return JSONResponse({"error_code": exc.code}, exc.status_code, headers=PRIVATE_HEADERS)


@router.post("/connect-sessions", response_model=ConnectStarted, status_code=201)
async def start(body: ConnectRequest, tenant: TenantContextDep, service: ConnectService):
    result = await service.start(tenant.tenant_id, body.return_url)
    await service.db.commit()
    return JSONResponse(ConnectStarted(**result).model_dump(mode="json"), 201, headers=PRIVATE_HEADERS)


@router.get("/connect-sessions/{token}", response_model=ConnectStatus, response_model_exclude_none=True)
async def status(token: str, tenant: TenantContextDep, service: ConnectService):
    result = await service.status(tenant.tenant_id, token)
    return JSONResponse(
        ConnectStatus(**result).model_dump(mode="json", exclude_none=True), headers=PRIVATE_HEADERS
    )


@router.get("/connect/go/{token}", include_in_schema=False)
async def launch(token: str, service: ConnectService):
    return RedirectResponse(await service.launch(token), 302, headers=PRIVATE_HEADERS)


@router.get("/connect/callback/{token}", include_in_schema=False)
async def callback(
    token: str, service: ConnectService, connected: str | None = None,
    profileId: str | None = None, accountId: str | None = None, error: str | None = None,
):
    return_url = await service.callback(token, connected, profileId, accountId, error)
    await service.db.commit()
    return RedirectResponse(return_url, 303, headers=PRIVATE_HEADERS)
