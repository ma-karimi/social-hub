from html import escape
from secrets import token_hex
from urllib.parse import parse_qs
from uuid import UUID

from cryptography.fernet import InvalidToken
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from social_hub.api.v2.instagram import PRIVATE_HEADERS, ConnectService
from social_hub.application.services.instagram_connect import PANEL_RETURN_PATH, ConnectError
from social_hub.infrastructure.db.repositories.tenant_repo import SQLAlchemyTenantRepo
from social_hub.shared.utils import hash_api_key

router = APIRouter(include_in_schema=False)
PANEL_PATH = "/app/connections"
COOKIE = "__Secure-instagram-connect"
PANEL_HEADERS = {
    **PRIVATE_HEADERS,
    "Content-Security-Policy": "default-src 'none'; form-action 'self'; frame-ancestors 'none'",
}

MESSAGES = {
    "INSTAGRAM_CONNECT_UNAVAILABLE": "اتصال اینستاگرام برای این حساب فعال نیست.",
    "INSTAGRAM_UPSTREAM_UNAVAILABLE": "سرویس اتصال در دسترس نیست. دوباره تلاش کنید.",
    "INSTAGRAM_AUTHORIZATION_DENIED": "دسترسی در اینستاگرام تأیید نشد.",
    "INSTAGRAM_ACCOUNT_UNVERIFIED": "مالکیت حساب برای این tenant تأیید نشد.",
}


def page(title: str, content: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(
        f'<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{title}</title><main><h1>{title}</h1>{content}</main></html>',
        status_code=status_code,
        headers=PANEL_HEADERS,
    )


@router.get(PANEL_PATH)
async def connections():
    return page("اتصال اینستاگرام", f"""
        <p>با یک حساب حرفه‌ای Business یا Creator وارد شوید.</p>
        <form method="post" action="{PANEL_PATH}">
          <label>کلید API حساب Social Hub
            <input name="api_key" type="password" maxlength="512" required dir="ltr">
          </label>
          <button type="submit">اتصال اینستاگرام</button>
        </form>
    """)


def failure(message: str, status_code: int = 400) -> HTMLResponse:
    return page(
        "وضعیت اتصال اینستاگرام",
        f'<p>{message}</p><p><a href="{PANEL_PATH}">شروع دوباره</a></p>',
        status_code,
    )


@router.post(PANEL_PATH)
async def connect_from_panel(request: Request, service: ConnectService):
    try:
        base_url = service.base_url
    except ConnectError as exc:
        return failure(MESSAGES[exc.code], exc.status_code)
    if request.headers.get("origin") != base_url:
        return failure("درخواست از مبدأ مجاز ارسال نشده است.", 403)
    if request.headers.get("content-type") != "application/x-www-form-urlencoded":
        return failure("درخواست اتصال معتبر نیست.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 4096:
            return failure("درخواست اتصال بیش از حد بزرگ است.", 413)
        body.extend(chunk)
    try:
        key = parse_qs(body.decode("utf-8"), max_num_fields=1)["api_key"][0]
    except (ValueError, KeyError):
        return failure("کلید API را وارد کنید.")

    key_hash = hash_api_key(key)
    tenant = await SQLAlchemyTenantRepo(service.db).get_by_api_key_hash(key_hash)
    if tenant is None or not tenant.is_active:
        return failure("کلید API معتبر نیست.", 401)
    panel_session = token_hex(16)
    return_url = f"{base_url}{PANEL_RETURN_PATH}?panel_session={panel_session}"
    try:
        result = await service.start(tenant.id, return_url, panel=True)
    except ConnectError as exc:
        return failure(MESSAGES.get(exc.code, "شروع اتصال ناموفق بود."), exc.status_code)

    cookie = service.encryptor.encrypt({
        "tenant_id": str(tenant.id), "key_hash": key_hash, "token": result["connect_token"],
    }).decode()
    await service.db.commit()
    response = RedirectResponse(result["authorize_url"], 303, headers=PRIVATE_HEADERS)
    response.set_cookie(
        f"{COOKIE}-{panel_session}", cookie, max_age=20 * 60, path=PANEL_RETURN_PATH,
        secure=True, httponly=True, samesite="lax",
    )
    return response


@router.get(PANEL_RETURN_PATH)
async def connection_return(request: Request, service: ConnectService, panel_session: str = ""):
    cookie = request.cookies.get(f"{COOKIE}-{panel_session}", "")
    try:
        data = service.encryptor.decrypt(cookie.encode())
        tenant_id = UUID(data["tenant_id"])
        tenant = await SQLAlchemyTenantRepo(service.db).get_by_api_key_hash(data["key_hash"])
        if tenant is None or not tenant.is_active or tenant.id != tenant_id:
            return failure("نشست اتصال معتبر نیست.", 401)
        result = await service.status(tenant_id, data["token"])
    except (InvalidToken, ValueError, KeyError, ConnectError):
        return failure("نشست اتصال در دسترس نیست.", 404)

    status = result["status"]
    if status == "completed" and result.get("username"):
        return page("اینستاگرام متصل شد", f'<p><bdi>@{escape(result["username"])}</bdi></p>')
    if status == "expired":
        return failure("زمان اتصال به پایان رسید.", 410)
    if status == "authorizing":
        return failure("اتصال هنوز تکمیل نشده است.")
    return failure(MESSAGES.get(result.get("error_code"), "اتصال اینستاگرام تکمیل نشد."))
