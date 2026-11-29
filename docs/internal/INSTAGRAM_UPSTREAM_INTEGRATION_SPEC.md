# مشخصات پیاده‌سازی اتصال اینستاگرام از طریق سرویس بالادستی

> **سند داخلی و محرمانه.** این سند نام سرویس‌دهندهٔ بالادستی (Zernio) را صریحاً می‌آورد، چون مرجع پیاده‌سازی است. محتوای آن هرگز نباید در OpenAPI، Postman، `docs/API.md`، پیام خطا یا هر خروجی دیگری که به مشتری می‌رسد کپی شود (قاعدهٔ §16).

| مشخصه | مقدار |
|---|---|
| نسخه | 2.1 |
| وضعیت | آمادهٔ پیاده‌سازی |
| تصمیم‌های 2.1 | (۱) نام فیلد کد خطا `error_code` (snake_case). (۲) خروجی اتصال یک `connect_token` از جنس خودمان به‌اضافهٔ endpointهای جدای `pages` و `select`. (۳) API فعلی `/api/v1` بدون تغییر قرارداد می‌ماند و سطح جدید زیر `/api/v2` ارائه می‌شود. |
| جایگزینِ | پیاده‌سازی v1 در branch `feature/instagram-integration-v1` |
| مرجع upstream | OpenAPI رسمی `https://docs.zernio.com/api/openapi` (بررسی‌شده در 2026-11-13) و `zernio-instagram-api-guide.md` |
| مخاطب | توسعه‌دهنده یا agentی که این قابلیت را از صفر روی `master` پیاده می‌کند |
| سند مرتبط | `docs/internal/CONNECTION_PANEL_SPEC.md` (پنل مدیریت اتصال و social applicationها) |

---

## فهرست

0. [خلاصهٔ اجرایی](#0-خلاصهٔ-اجرایی)
1. [الزامات و معیار پذیرش](#1-الزامات-و-معیار-پذیرش)
2. [درس‌های v1 و قاعده‌های پیشگیرانه](#2-درسهای-v1-و-قاعدههای-پیشگیرانه)
3. [واژه‌نامه](#3-واژهنامه)
4. [معماری](#4-معماری)
5. [ایزوله‌سازی tenantها](#5-ایزولهسازی-tenantها)
6. [مدل داده](#6-مدل-داده)
7. [کلاینت داخلی upstream](#7-کلاینت-داخلی-upstream)
8. [اتصال اکانت (Connect)](#8-اتصال-اکانت-connect)
9. [سطح API عمومی یکپارچه](#9-سطح-api-عمومی-یکپارچه)
10. [قواعد اعتبارسنجی](#10-قواعد-اعتبارسنجی)
11. [خط انتشار پست](#11-خط-انتشار-پست)
12. [مدل خطا و نگاشت خطاهای upstream](#12-مدل-خطا-و-نگاشت-خطاهای-upstream)
13. [Webhookها](#13-webhookها)
14. [مدیا: آپلود و relay](#14-مدیا-آپلود-و-relay)
15. [کنترل قابلیت‌های Facebook Login](#15-کنترل-قابلیتهای-facebook-login)
16. [جلوگیری از نشت برند upstream](#16-جلوگیری-از-نشت-برند-upstream)
17. [OpenAPI دوزبانه و مستندات عمومی](#17-openapi-دوزبانه-و-مستندات-عمومی)
18. [امنیت](#18-امنیت)
19. [مشاهده‌پذیری](#19-مشاهدهپذیری)
20. [استراتژی تست](#20-استراتژی-تست)
21. [توسعه‌پذیری: افزودن پلتفرم جدید](#21-توسعهپذیری-افزودن-پلتفرم-جدید)
22. [نقشهٔ راه پیاده‌سازی](#22-نقشهٔ-راه-پیادهسازی)
23. [ریسک‌های باز و سؤال‌های upstream](#23-ریسکهای-باز-و-سؤالهای-upstream)
- [پیوست A: نگاشت کامل endpointها](#پیوست-a-نگاشت-کامل-endpointها)
- [پیوست B: نگاشت رویدادهای webhook](#پیوست-b-نگاشت-رویدادهای-webhook)
- [پیوست C: پیکربندی](#پیوست-c-پیکربندی)
- [پیوست D: چک‌لیست هر Pull Request](#پیوست-d-چکلیست-هر-pull-request)

---

## 0. خلاصهٔ اجرایی

ما یک API چندمستأجری (multi-tenant) با برند **Codenegar** می‌سازیم. این API اتصال، انتشار، inbox، کامنت، automation و analytics اینستاگرام را از طریق سرویس بالادستی انجام می‌دهد، و تلگرام، بله و ایتا را هم با همان قرارداد یکپارچه سرو می‌کند. مشتری (tenant) هیچ‌وقت نباید بفهمد سرویس بالادستی چیست.

این سطح جدید زیر `/api/v2` ارائه می‌شود. API فعلی `/api/v1` (که پنل لاراول به آن وصل است) بدون تغییر قرارداد باقی می‌ماند (§4.6).

سه اصل غیرقابل‌مذاکره، که v1 هر سه را نقض کرده بود:

1. **ایزوله‌سازی tenant در چند لایهٔ مستقل** (§5). این لایه‌ها عبارت‌اند از: فیلتر tenant در دیتابیس، یک profile جدا برای هر tenant در upstream، یک API key محدود به همان profile، فیلتر اجباری `accountId` در هر فراخوانی، و شناسه‌های رمزشده برای اشیای upstream. هر لایه باید **به‌تنهایی** جلوی نشت را بگیرد.
2. **هیچ دادهٔ upstream مستقیم به tenant نمی‌رسد.** هر request و response یک DTO صریح با نام‌گذاری خودمان دارد. بدنهٔ `dict` خام، پاس‌دادن JSON upstream و «snake_case کردن و برگرداندن» ممنوع است (§9، §16).
3. **هیچ مسیر upstream بدون تطبیق با spec رسمی وارد کد نمی‌شود.** همهٔ مسیرها در یک registry واحد تعریف می‌شوند و یک contract test آن‌ها را با snapshot رسمی OpenAPI مقایسه می‌کند (§7.2).

---

## 1. الزامات و معیار پذیرش

### 1.1 الزامات اصلی (از درخواست اولیه)

| کد | الزام | معیار پذیرش قابل‌تست |
|---|---|---|
| R1 | انتزاع کامل از upstream: نام، ساختار، فیلدها و مسیرهای آن در هیچ endpoint، پاسخ یا خطایی دیده نشود. کلید و base URL فقط در لایهٔ client داخلی باشند. | `tests/guards/test_no_vendor_leak.py` سبز باشد (§16). هیچ schema عمومی فیلدی با نام upstream نداشته باشد. |
| R2 | اتصال فقط از طریق backend، در دو حالت standard و headless، با headless به‌عنوان پیش‌فرض. خروجی یک `connect_token` (opaque و متعلق به خودمان، نه توکن upstream) به‌اضافهٔ endpointهای جدای `GET .../pages` و `POST .../select` است. `login_method=instagram_login` پیش‌فرض است و `facebook_login` فقط با درخواست صریح. | تست‌های §8. اجرای کامل flow در staging با اکانت تست واقعی. |
| R3 | تنظیم قابلیت‌های وابسته به Facebook Login برای هر tenant (ads، catalog audio، paid partnership، comment likes). قابلیت غیرفعال با 400 صریح رد شود و هرگز بی‌صدا نادیده گرفته نشود. یک endpoint برای خواندن و تنظیم این مقادیر وجود داشته باشد. | تست‌های §15. |
| R4 | `timezone` پیش‌فرض `Asia/Tehran` باشد. | تست ساخت پست بدون timezone. |
| R5 | پوشش کامل راهنما: quota، پست (انتشار، زمان‌بندی، پیش‌نویس) با idempotency، همهٔ فیلدهای `platformSpecificData`، مدیا، analytics، inbox، کامنت، follow-status، ice breakers، automationها، webhookها، محدودیت‌ها و خطاها (شامل 207). | ماتریس پوشش در پیوست A، که هر ردیفش حداقل یک تست دارد. |
| R6 | OpenAPI دوزبانه (fa و en) شامل عنوان‌ها، توضیح فیلدها و مثال‌ها. قابلیت‌های وابسته به Facebook Login با «نیازمند اتصال با Facebook Login» علامت بخورند. نام سرویس **Codenegar** باشد و هیچ ردی از upstream نماند. | `test_openapi_fa_complete` و `test_no_vendor_leak` (§17). |
| R7 | هر خطا یک `error_code` انگلیسی پایدار (درخواست اولیه `errorCode` بود و برای هماهنگی با کانونشن snake_case پروژه `error_code` تصویب شد) و یک `message` داشته باشد که بر اساس `Accept-Language` انتخاب شود (پیش‌فرض انگلیسی). لاگ‌ها انگلیسی باشند. | تست‌های §12. |
| R8 | ارتباط با upstream فقط با HTTP مستقیم (httpx) باشد و هیچ SDK یا پکیجی از upstream استفاده نشود. | `test_no_vendor_sdk_dependency` روی `pyproject.toml`. |

### 1.2 الزامات جدید (حاصل ممیزی v1)

| کد | الزام | معیار پذیرش |
|---|---|---|
| R9 | ایزوله‌سازی tenant در همهٔ لایه‌ها | مجموعه تست `tests/isolation/` (§5.5) |
| R10 | هیچ state قابل‌تغییر مشترک بین requestها وجود نداشته باشد (ایمنی هم‌زمانی) | `tests/isolation/test_concurrency.py` |
| R11 | هر endpoint upstream با spec رسمی تطبیق داده شود | `tests/contract/test_upstream_endpoints.py` |
| R12 | هیچ passthrough وجود نداشته باشد: همهٔ ورودی‌ها و خروجی‌ها typed باشند | `tests/architecture/test_no_untyped_bodies.py` و قراردادهای import-linter |
| R13 | تجربهٔ اتصال white-label باشد، و محدودیت‌های شناخته‌شده‌اش مستند و تست شوند | چک‌لیست staging در §8.11 |
| R14 | امنیت عملیاتی: احراز هویت ادمین، نبود secret در صف، و امضای webhook اجباری | §18 |
| R15 | پشتیبانی از workspace جدای upstream برای هر tenant (برای محدودیت‌ها)، که مالکیتش همچنان با ماست | §5.4 |
| R16 | قرارداد `/api/v1` (مسیرها، بدنه‌ها، قالب خطای `{"detail": ...}`) بدون تغییر بماند و همهٔ قابلیت‌های جدید فقط زیر `/api/v2` ارائه شوند | `tests/contract/test_v1_frozen.py` (snapshot از OpenAPI فعلی v1) |

---

## 2. درس‌های v1 و قاعده‌های پیشگیرانه

هر ردیف یک مشکل واقعی v1 (یا master) است، همراه با قاعده‌ای که جلوی تکرارش را می‌گیرد و تست یا ابزاری که آن قاعده را **خودکار** اجرا می‌کند. هیچ قاعده‌ای فقط به «دقت توسعه‌دهنده» تکیه نمی‌کند.

| # | مشکل | علت ریشه‌ای | قاعدهٔ جدید | اجرای خودکار |
|---|---|---|---|---|
| 1 | inbox، کامنت، automation و analytics همهٔ tenantها به هم نشت می‌کرد | فراخوانی بدون `accountId`، یک `profileId` مشترک و یک کلید مشترک | ایزوله‌سازی چندلایه (§5). امضای متدهای client بدون `AccountScope` یا `ProfileScope` اصلاً ساخته نمی‌شود. | `tests/isolation/*` و spy روی transport |
| 2 | race condition در `_LazyRegistry.bind_session` | یک singleton قابل‌تغییر که در هر request mutate می‌شد | Container فقط اشیای immutable و stateless نگه می‌دارد. سرویس‌ها در هر request ساخته می‌شوند. | `Container` از نوع `@dataclass(frozen=True)`، به‌اضافهٔ تست هم‌زمانی |
| 3 | حدود ۱۵ مسیر حدسی یا اشتباه در upstream | مسیرها از متن راهنما حدس زده شده بودند، نه از spec | همهٔ مسیرها فقط در `endpoints.py` تعریف می‌شوند. contract test آن‌ها را با snapshot رسمی مقایسه می‌کند و CI شبانه spec زنده را diff می‌گیرد. | `tests/contract/` و CI job `upstream-spec-drift` |
| 4 | اتصال headless (حالت پیش‌فرض) کار نمی‌کرد | فرض وجود `/connect/pages` و `/connect/select-page` | flow دقیقاً طبق §8 پیاده می‌شود: `/v1/connect/instagram/select-account` با `X-Temp-Token`. | تست respx با نمونه‌های spec و e2e در staging |
| 5 | passthrough خام و بدنه‌های `dict` | `_public(data)` و `body: dict` | DTO صریح، `extra="forbid"` روی requestها، و presenter صریح برای responseها | تست معماری: هیچ پارامتر route از نوع `dict` یا `Any` نیست. لایهٔ `api` حق import از `infrastructure.upstream` را ندارد. |
| 6 | URLهای upstream به جای بازنویسی خالی می‌شدند | scrub با regex روی JSON خام | هر فیلد URL در DTOها از نوع `RelayUrl` است و mapper آن را به relay تبدیل می‌کند. | تست: هیچ فیلد `str` با نام `*_url` در response schemaها نیست، مگر از نوع `RelayUrl` یا `ExternalUrl`. |
| 7 | مسیر webhook با پیشوند تکراری، و نادیده گرفتن امضا وقتی secret خالی بود | خطای prefix در router و secret اختیاری | یک router واحد. secret اجباری است و برنامه بدون آن در محیط غیر-dev بالا نمی‌آید. | snapshot جدول routeها و تست startup |
| 8 | نگاشت ناقص خطاها (409، 429، 401 و 207) | یک `UPSTREAM_ERROR` عمومی برای همه | جدول نگاشت کامل §12.3 | تست parametrized برای هر ردیف جدول |
| 9 | نبود اعتبارسنجی محلی و بررسی quota قبل از انتشار | — | §10 و §11.3 | تست واحد |
| 10 | معنای اشتباه DELETE و PUT پست | ناآگاهی از محدودیت upstream: پست منتشرشدهٔ اینستاگرام حذف یا unpublish نمی‌شود | ماتریس قابلیت و خطای صریح `POST_STATE_CONFLICT` | تست |
| 11 | adapter رباتی پست‌های draft و scheduled را فوراً منتشر می‌کرد | نبود scheduler | زمان‌بندی پلتفرم‌های native با Arq (`_defer_until`) | تست |
| 12 | OpenAPI فارسی عملاً ترجمه نشده بود | fallback بی‌صدا به انگلیسی | کاتالوگ ترجمه. اگر کلید فارسی نباشد build شکست می‌خورد. | `test_openapi_fa_complete` |
| 13 | خطاهای 422 و `HTTPException` در قالب envelope نبودند | handlerهای پیش‌فرض FastAPI | handler سراسری برای همهٔ انواع خطا | تست |
| 14 | نام upstream در کد و مستندات عمومی | نام‌گذاری موردی | allowlist مسیرهایی که اجازهٔ آوردن نام را دارند، و guard در CI | `test_no_vendor_leak` |
| 15 | routeهای `/api/v1/tenants` در master **بدون احراز هویت** هستند | فراموش‌شدن admin auth | routeهای ادمین v2 زیر `/api/v2/admin/*` با توکن ادمین (جزئیات در سند پنل). `/api/v1/tenants` تنها استثنای قاعدهٔ «v1 دست‌نخورده» است (§4.6). | تست: هر route ادمین بدون توکن 401 برمی‌گرداند. |
| 16 | `process_interaction_job` در master اعتبارنامه‌های رمزگشایی‌شده را داخل payload صف Redis می‌گذارد | راحتی پیاده‌سازی | در payload صف فقط شناسه می‌رود. worker خودش داده را می‌خواند و رمزگشایی می‌کند. | تست: payload هیچ jobی کلید `credentials`، `token` یا `secret` ندارد. |

---

## 3. واژه‌نامه

| اصطلاح | تعریف |
|---|---|
| **Tenant** | مشتری B2B ما که با `X-API-Key` احراز هویت می‌شود. |
| **Upstream** | سرویس‌دهندهٔ بالادستی (Zernio). در کد بیرون از پکیج provider فقط با این نام خنثی به آن اشاره می‌شود. |
| **Upstream Workspace** | حساب ما نزد upstream که یک **master key** دارد. پیش‌فرض یکی است، ولی می‌توان برای یک tenant workspace جدا تعریف کرد (R15). |
| **Upstream Profile** | ظرف اکانت‌ها در upstream. **برای هر tenant دقیقاً یکی** ساخته می‌شود، با `externalId = tenant_id`. |
| **Scoped Key** | API key در upstream با `scope=profiles` که فقط به profile همان tenant دسترسی دارد. همهٔ فراخوانی‌های مسیر tenant با این کلید انجام می‌شوند. |
| **Social Account** | اکانت متصل‌شده (اینستاگرام، تلگرام و غیره). شناسهٔ عمومی آن UUID خودمان است. |
| **Connect Session** | رکورد یک فرایند اتصال، با TTL پانزده‌دقیقه‌ای. شناسهٔ داخلی (UUID) آن هرگز بیرون نمی‌رود. |
| **Connect Token** | شناسهٔ عمومی و opaque یک connect session (`ctk_…`، ۳۲ بایت تصادفی که فقط هشش ذخیره می‌شود). کاملاً متعلق به ماست و هیچ ربطی به `connect_token` upstream ندارد (آن یکی فقط رمزشده در دیتابیس می‌ماند). |
| **Provider** | پیاده‌سازی portها برای upstream، در پکیج `infrastructure/upstream/zernio/`. |
| **Native Adapter** | پیاده‌سازی portها برای پلتفرم‌های ربات‌محور (تلگرام، بله، ایتا) با driverهای موجود. |
| **Opaque Ref** | شناسهٔ رمزشده و قطعی (deterministic) که به جای شناسهٔ خام upstream به tenant داده می‌شود. برای گفتگو، پیام، کامنت، پست پلتفرم، استوری و گزینهٔ Page استفاده می‌شود (§5.2، لایهٔ L6). |
| **Relay URL** | URL روی دامنهٔ خودمان که مدیای upstream را stream می‌کند، بدون اینکه آن را ذخیره کند (§14). |

---

## 4. معماری

### 4.1 نمای کلی

```mermaid
flowchart LR
  T[Tenant / Panel] -->|X-API-Key| API[FastAPI /api/v2/social]
  A[Operator / Panel] -->|Admin token| ADM[FastAPI /api/v2/admin]
  API --> SVC[Application services]
  ADM --> SVC
  SVC --> PORTS{{Ports}}
  PORTS --> UP[Upstream provider<br/>infrastructure/upstream/zernio]
  PORTS --> NAT[Native adapters<br/>Telegram / Bale / Eitaa]
  UP --> HTTP[httpx transport] --> EXT[(Upstream API)]
  EXT -->|signed webhooks| ING[/api/v2/social/ingress/upstream/{workspace_id}/]
  ING --> Q[(Arq / Redis)] --> SVC
  SVC --> DB[(PostgreSQL)]
  SVC --> OUT[Tenant outbound webhooks]
  T -->|img/video src| RELAY[/media relay/] --> EXT
```

### 4.2 ساختار پوشه‌ها (هدف)

```
src/social_hub/
  api/
    errors/            # envelope, exception handlers, catalog (en/fa)
    i18n/              # Accept-Language parsing
    openapi/           # bilingual builder + texts.en.yaml / texts.fa.yaml
    schemas/social/    # request/response DTOs (public contract)
    v1/                # FROZEN legacy API (posts, connections, tenants, webhooks) — unchanged
    v2/social/         # accounts, connect, posts, media, inbox, comments,
                       # automations, analytics, instagram, settings,
                       # tenant_webhooks, ingress, relay
    v2/admin/          # see CONNECTION_PANEL_SPEC.md
  application/
    context.py         # TenantContext, AccountScope, ProfileScope
    ports/             # connect, accounts, publishing, media, inbox,
                       # comments, automations, analytics, instagram_extras
    adapters/          # platform registry + capability matrix
    services/          # connect, account, post, inbox, comment, automation,
                       # analytics, provisioning, ingress, tenant_webhook,
                       # feature_gate, scope_resolver
    validators/        # instagram.py, telegram.py, ...
  domain/
    entities/          # social_account, connect_session, upstream_binding,
                       # media_asset, post, publication, automation
    value_objects/     # platform, capabilities, facebook_features,
                       # login_method, opaque_ref, schedule
    errors.py          # ErrorCode + SocialHubError hierarchy
  infrastructure/
    upstream/
      __init__.py      # exports build_upstream_provider() only
      zernio/          # transport, endpoints, client, dto, mappers,
                       # errors, webhooks, provider, media_hosts
    platforms/         # existing Telegram/Bale/Eitaa drivers
    crypto/            # MultiFernet secrets, AES-SIV opaque refs, relay tokens
    db/                # models, repositories, alembic
    queue/jobs/
```

### 4.3 قواعد وابستگی (اجرا با import-linter در CI)

```ini
[importlinter:contract:layers]
name = Layered architecture
type = layers
layers =
    social_hub.api
    social_hub.application
    social_hub.domain

[importlinter:contract:upstream-isolation]
name = Only the composition root may import the upstream package
type = forbidden
source_modules =
    social_hub.api
    social_hub.application
    social_hub.domain
forbidden_modules =
    social_hub.infrastructure.upstream
```

### 4.4 Portها (قرارداد بین application و provider)

هر port یک `Protocol` است. **همهٔ متدها یک scope را به‌عنوان پارامتر اول می‌گیرند** و هیچ متدی بدون scope وجود ندارد.

```python
@dataclass(frozen=True, slots=True)
class UpstreamCredentials:
    workspace_id: UUID
    base_url: str
    api_key: SecretStr          # tenant's scoped key; never the master key
    profile_id: str

@dataclass(frozen=True, slots=True)
class ProfileScope:
    tenant_id: UUID
    upstream: UpstreamCredentials

@dataclass(frozen=True, slots=True)
class AccountScope:
    tenant_id: UUID
    account: SocialAccount       # loaded with tenant filter
    upstream: UpstreamCredentials

    @property
    def upstream_account_id(self) -> str: ...


class InboxPort(Protocol):
    async def list_conversations(self, scope: AccountScope, q: ConversationQuery) -> Page[Conversation]: ...
    async def get_conversation(self, scope: AccountScope, ref: ConversationRef) -> Conversation: ...
    async def list_messages(self, scope: AccountScope, ref: ConversationRef, q: MessageQuery) -> Page[Message]: ...
    async def send_message(self, scope: AccountScope, ref: ConversationRef, cmd: SendMessage, idem: IdempotencyKey) -> Message: ...
```

فقط `ScopeResolver` اجازهٔ ساختن scope را دارد:

```python
class ScopeResolver:
    async def for_account(self, ctx: TenantContext, account_id: UUID, *, platform: Platform | None = None) -> AccountScope:
        account = await self._accounts.get_for_tenant(ctx.tenant_id, account_id)   # raises ACCOUNT_NOT_FOUND
        if platform and account.platform != platform: raise AccountNotFound()
        if account.status != AccountStatus.CONNECTED: raise AccountNeedsReconnect()
        binding = await self._bindings.get_ready(ctx.tenant_id)                       # raises SERVICE_UNAVAILABLE if not provisioned
        return AccountScope(ctx.tenant_id, account, binding.credentials(self._crypto))
```

### 4.5 ترکیب‌بندی و هم‌زمانی

- `Container` یک `@dataclass(frozen=True, slots=True)` است و فقط این‌ها را نگه می‌دارد: `settings`، `session_factory`، یک `httpx.AsyncClient` مشترک (thread-safe و stateless از نظر tenant)، سرویس‌های crypto و arq pool.
- سرویس‌ها و providerها در هر request با `Depends` ساخته می‌شوند و هیچ‌کدام state مربوط به tenant را در فیلد نگه نمی‌دارند. scope همیشه به‌صورت پارامتر جابه‌جا می‌شود.
- **ممنوع:** متغیر ماژولی قابل‌تغییر، متدهایی مثل `bind_session` یا `set_tenant`، و cache سطح ماژول که کلیدش tenant نیست.
- jobهای Arq هم با همان `ScopeResolver` scope می‌سازند. payload jobها فقط شناسه دارد.

### 4.6 هم‌زیستی با API نسخهٔ v1

| موضوع | v1 (`/api/v1`) | v2 (`/api/v2`) |
|---|---|---|
| مصرف‌کننده | پنل لاراول فعلی | پنل لاراول (پس از مهاجرت) و مشتریان B2B |
| قرارداد | **منجمد**: مسیرها، بدنه‌ها و قالب خطای `{"detail": ...}` تغییر نمی‌کنند. قابلیت جدید اضافه نمی‌شود. | همهٔ قابلیت‌های این سند |
| کد | `api/v1/*` و سرویس‌ها، commandها و jobهای فعلی بدون تغییر رفتار | لایه‌های جدید §4.2 |
| جدول‌ها | `platform_connections`، `posts`، `publications`، `buttons`، `platform_messages`، `interaction_events` بدون تغییر schema | جدول‌های **جدید** §6. migrationها فقط افزایشی‌اند و هیچ جدول v1 را تغییر نمی‌دهند. |
| خطا | handlerهای فعلی | envelope §12. handlerهای سراسری بر اساس پیشوند مسیر فقط روی `/api/v2` اعمال می‌شوند. |
| OpenAPI | `/openapi.json` و `/docs` فعلی (در production فقط داخلی) | اسناد جدا (§17) |
| اینستاگرام | پشتیبانی نمی‌شود | ✓ |

**استثناهای قاعدهٔ «v1 دست‌نخورده»** (فقط اصلاحات امنیتی و داخلی که قرارداد را عوض نمی‌کنند):
1. `process_interaction_job`: payload صف فقط شناسه می‌گیرد و credentials را worker خودش می‌خواند. رفتار بیرونی تغییری نمی‌کند.
2. `/api/v1/tenants`: فعلاً بدون احراز هویت است. تا وقتی لاراول توکن ادمین را بفرستد، دسترسی به آن در reverse proxy به IP پنل محدود می‌شود. پس از هماهنگی با لاراول، همین route توکن ادمین (`Authorization: Bearer`) می‌خواهد. این تنها تغییر قراردادی v1 است و زمانش با تیم لاراول هماهنگ می‌شود (ریسک R-12).

**انتقال اتصال‌های native از v1 به v2:** عملیات opt-in و اپراتوری برای هر tenant (`POST /api/v2/admin/tenants/{id}/import-v1-connections`):
- هر `platform_connection` فعال به یک `social_account` با `provider='native'` و `legacy_connection_id` کپی می‌شود (credentials با کلیدهای جدید دوباره رمز می‌شوند).
- چون webhook هر ربات تلگرام یا بله فقط یک URL دارد، پس از import webhook ربات به ingress نسخهٔ v2 منتقل و `platform_connection` متناظر `is_active=false` می‌شود. یعنی یک ربات هم‌زمان نمی‌تواند در هر دو نسخه فعال باشد (ریسک R-13).
- پست‌ها و publicationهای قبلی v1 منتقل نمی‌شوند و فقط از v1 قابل خواندن‌اند.

**پایان عمر v1:** تاریخ مشخصی ندارد. وقتی لاراول کاملاً به v2 مهاجرت کرد، sunset با header `Deprecation` و `Sunset` (RFC 8594) اعلام می‌شود.

---

## 5. ایزوله‌سازی tenantها

### 5.1 مدل تهدید

| # | تهدید | مثال |
|---|---|---|
| T1 | خواندن دادهٔ tenant دیگر | دیدن DM، کامنت یا analytics اکانت B توسط tenant A |
| T2 | اقدام روی اکانت tenant دیگر | انتشار، پاسخ یا حذف با `account_id` متعلق به B |
| T3 | جعل شناسهٔ upstream | فرستادن `conversationId` یا `commentId` متعلق به B همراه با `account_id` خود A |
| T4 | رسیدن رویداد webhook به tenant اشتباه | پیام دریافتی B به endpoint مربوط به A ارسال شود |
| T5 | باگ در کد ما | فراموش شدن فیلتر در یک endpoint جدید |
| T6 | هم‌زمانی | قاطی شدن context دو request هم‌زمان |
| T7 | سوءاستفاده از delegation در پنل | اپراتور به‌نام tenant اشتباه عمل کند (سند پنل §6) |

### 5.2 لایه‌های دفاعی

**L1 — دیتابیس.** هر جدول دارای دادهٔ tenant ستون `tenant_id NOT NULL` و index دارد. repositoryهای مسیر tenant فقط متدهایی به شکل `get_for_tenant(tenant_id, id)` و `list_for_tenant(tenant_id, ...)` دارند و متد `get_by_id` بدون tenant در آن‌ها وجود ندارد. (در فاز بعد می‌توان Postgres Row-Level Security را هم اضافه کرد.)

**L2 — یک profile جدا در upstream برای هر tenant.** هنگام provisioning:

```http
POST /v1/profiles
Authorization: Bearer <MASTER KEY>
Idempotency-Key: <tenant_uuid>
{"name": "tenant-<tenant_uuid>", "externalId": "<tenant_uuid>", "timezone": "Asia/Tehran"}
```

- اگر 409 با کد `profile_external_id_conflict` برگشت، شناسه با `GET /v1/profiles?externalId=<tenant_uuid>` بازیابی می‌شود. این کار provisioning را idempotent می‌کند.
- اگر پلن upstream سقف تعداد profile داشته باشد، پاسخ 403 `Profile limit exceeded` است. در این حالت binding وضعیت `failed` می‌گیرد و به اپراتور هشدار داده می‌شود (ریسک §23).

**L3 — یک API key محدود به profile برای هر tenant.**

```http
POST /v1/api-keys
Authorization: Bearer <MASTER KEY>
{"name": "tenant-<tenant_uuid>", "scope": "profiles", "profileIds": ["<profile_id>"], "permission": "read-write"}
```

- مقدار کلید فقط یک بار برمی‌گردد. آن را با MultiFernet رمز می‌کنیم و `apiKey.id` را هم برای حذف و چرخش (rotation) نگه می‌داریم.
- **همهٔ** فراخوانی‌های مسیر tenant با این کلید انجام می‌شوند. master key فقط در `ProvisioningService` و API ادمین استفاده می‌شود.
- حتی اگر یک باگ در کد ما فیلتر `accountId` را فراموش کند، upstream فقط دادهٔ profile همان tenant را برمی‌گرداند.
- **محدودیت شناخته‌شده:** کلید محدود به profile روی `webhooks/settings`، `webhooks/logs` و `webhooks/test` پاسخ 403 می‌گیرد. این مشکلی نیست، چون این عملیات فقط با master key انجام می‌شوند.
- چرخش کلید: کلید جدید ساخته می‌شود، binding به‌صورت atomic به آن تغییر می‌کند، و بعد کلید قدیمی با `DELETE /v1/api-keys/{keyId}` حذف می‌شود.

**L4 — پارامتر scope اجباری.** امضای متدهای client طوری است که بدون scope اصلاً قابل فراخوانی نیست. client خودش `accountId` یا `profileId` را تزریق می‌کند و caller نمی‌تواند آن را حذف کند:

| endpoint upstream | فیلتری که client همیشه می‌فرستد |
|---|---|
| `GET /v1/inbox/conversations` | `accountId` + `platform=instagram` |
| `GET /v1/inbox/comments` | `accountId` + `platform=instagram` |
| `GET /v1/comment-automations` | `profileId` (این endpoint فیلتر `accountId` ندارد، پس نتیجه بعداً با `accountId` فیلتر می‌شود) |
| `GET /v1/analytics` | `accountId` + `profileId` |
| `GET /v1/posts` | `profileId` + در صورت نیاز `accountId` |
| `GET /v1/accounts` | `profileId` |
| `GET /v1/accounts/health` | `profileId` |

**L5 — بررسی پاسخ.** provider بعد از هر list بررسی می‌کند که شناسهٔ اکانت هر آیتم با scope یکی باشد. هر آیتم ناهمخوان حذف می‌شود و یک لاگ `isolation_violation` در سطح error به‌اضافهٔ یک metric ثبت می‌شود. در تست‌ها همین وضعیت باعث exception می‌شود.

**L6 — Opaque Ref.** شناسهٔ اشیای upstream که به tenant داده می‌شوند (گفتگو، پیام، کامنت، پست پلتفرم، استوری و گزینهٔ Page در connect) با **AES-SIV** رمز می‌شوند. AES-SIV رمزنگاری قطعی و احراز‌هویت‌شده است:

```
ref = "<kind-prefix>_" + base64url( AESSIV(key).encrypt( kind | tenant_id | account_id | upstream_id [| parent_id] ) )
kinds: cv (conversation), msg, cmt (comment), pp (platform post), st (story), pg (page option), aut (automation upstream id - optional)
```

- **قطعی است:** یک شیء همیشه یک ref ثابت دارد، در listها و در webhookها. پس کلاینت می‌تواند dedupe کند.
- **احراز‌هویت‌شده است:** ref جعلی یا دست‌کاری‌شده رمزگشایی نمی‌شود و نتیجه‌اش 404 است.
- **به tenant و اکانت گره خورده است:** اگر `tenant_id` یا `account_id` داخل ref با scope یکی نباشد، نتیجه 404 است. این تهدید T3 را کامل می‌بندد.
- شناسهٔ والد هم داخل ref است. برای مثال ref کامنت `post_id` پلتفرم را هم دارد، چون upstream برای hide، delete و private-reply به هر دو نیاز دارد.
- کلید رمزنگاری `OPAQUE_REF_KEY` (۶۴ بایت) است. برای چرخش، ref نسخه‌دار ساخته می‌شود (`v1.`).
- cursorهای صفحه‌بندی upstream هم با همین روش (`kind=cur`) پیچیده می‌شوند تا cursor خام upstream به بیرون نرسد.

**L7 — مسیریابی webhook.** هر رویداد ورودی بر اساس `(workspace_id, accountId)` به یک `social_account` و از آنجا به tenant نگاشت می‌شود. اگر payload `profileId` داشت، باید با `binding.upstream_profile_id` یکی باشد. رویدادی که اکانتش ناشناخته است قرنطینه می‌شود و هرگز به‌صورت broadcast ارسال نمی‌شود (§13).

**L8 — یکتایی مالکیت.** محدودیت `UNIQUE(workspace_id, upstream_account_id)` روی `social_accounts` وجود دارد. علاوه بر این، callback اتصال قبل از bind کردن بررسی می‌کند که اکانت در `GET /v1/accounts?profileId=<profile tenant>` (با کلید scoped) دیده شود.

### 5.3 جریان provisioning

```mermaid
sequenceDiagram
  participant Admin as Admin API / Panel
  participant PS as ProvisioningService
  participant UP as Upstream (master key)
  participant DB
  Admin->>PS: provision(tenant_id)
  PS->>DB: binding(status=pending)
  PS->>UP: POST /v1/profiles (Idempotency-Key=tenant_id, externalId=tenant_id)
  alt 409 conflict
    PS->>UP: GET /v1/profiles?externalId=tenant_id
  end
  PS->>UP: POST /v1/api-keys (scope=profiles, profileIds=[profile])
  PS->>DB: binding(status=ready, profile_id, scoped_key_encrypted, key_id)
  Note over PS: on any failure → status=failed, last_error_code, retry via Arq with backoff
```

- provisioning هنگام ساخت tenant به‌صورت خودکار enqueue می‌شود. endpointهای مسیر tenant تا وقتی binding وضعیت `ready` نگرفته پاسخ `503 SERVICE_UNAVAILABLE` با پیام «در حال آماده‌سازی» می‌دهند.
- حذف tenant ترتیب مشخصی دارد: اول همهٔ اکانت‌ها disconnect می‌شوند، بعد `DELETE /v1/profiles/{id}` فراخوانی می‌شود (upstream تا وقتی اکانت فعال وجود دارد 400 برمی‌گرداند)، و در آخر `DELETE /v1/api-keys/{keyId}`.

### 5.4 workspace جدا برای یک tenant (R15)

- جدول `upstream_workspaces` چند workspace را نگه می‌دارد که همه متعلق به ما هستند. هر tenant از طریق binding به یکی از آن‌ها وصل است. پیش‌فرض workspaceای است که `is_default=true` دارد.
- انتقال tenant به workspace دیگر یک عملیات اپراتوری است: provision در workspace جدید، اتصال مجدد همهٔ اکانت‌ها توسط کاربر (اکانت‌ها بین workspaceها منتقل نمی‌شوند)، و در آخر deprovision workspace قدیم. پنل این کار را به‌صورت یک wizard ارائه می‌دهد (سند پنل).
- webhook برای هر workspace یک subscription جدا دارد (§13).

### 5.5 مجموعه تست ایزوله‌سازی (اجباری در CI)

`tests/isolation/` با دو tenant (A و B) و یک upstream جعلی (respx) که همهٔ requestها را همراه با کلید و پارامترها ثبت می‌کند:

1. **`test_cross_tenant_access.py`:** فهرست endpointها **خودکار** از OpenAPI تولید می‌شود. هر endpoint یک بار به‌نام B با شناسه‌ها و refهای A فراخوانی می‌شود. انتظار: پاسخ 404 با کد `*_NOT_FOUND`، و هیچ request upstreamی با scope متعلق به A ثبت نشده باشد.
2. **`test_upstream_scope_invariant.py`:** پس از اجرای کل suite، هر request ثبت‌شده (به‌جز provisioning) باید: (a) با کلید scoped همان tenant فرستاده شده باشد، (b) `accountId` یا `profileId` همان tenant را داشته باشد.
3. **`test_opaque_ref_binding.py`:** ref متعلق به A که در request مربوط به B استفاده شود، و ref دست‌کاری‌شده، هر دو 404 بدهند.
4. **`test_webhook_routing.py`:** رویداد مربوط به اکانت A هرگز وارد صف outbound مربوط به B نشود. رویداد با اکانت ناشناخته قرنطینه شود.
5. **`test_concurrency.py`:** دویست request درهم‌تنیده از A و B با `asyncio.gather` اجرا شوند و برای هر request جفت (کلید، `accountId`) درست باشد.
6. **`test_response_filtering.py`:** upstream جعلی عمداً آیتمی از اکانت دیگر برگرداند. انتظار: آیتم حذف شود و `isolation_violation` ثبت شود.

---

## 6. مدل داده

> **هم‌زیستی با v1 (§4.6):** جدول‌های فعلی (`platform_connections`، `posts`، `publications`، `buttons` و غیره) و محدودیت `uq_tenant_platform` دست نمی‌خورند. همهٔ جدول‌های زیر برای v2 **جدید** هستند و migrationها فقط افزایشی‌اند. در v2 یک tenant می‌تواند چند اکانت از یک پلتفرم داشته باشد. انتقال اتصال‌های native از v1 فقط با import صریح انجام می‌شود (§4.6).

```sql
-- Upstream workspaces (owned by us)
upstream_workspaces(
  id uuid pk, name text not null, base_url text not null,
  master_key_encrypted bytea not null,
  webhook_secret_encrypted bytea not null, upstream_webhook_id text null,
  is_default bool not null default false,  -- partial unique index where is_default
  status text not null check (status in ('active','disabled')),
  created_at timestamptz, updated_at timestamptz)

tenant_upstream_bindings(
  tenant_id uuid pk references tenants on delete restrict,
  workspace_id uuid not null references upstream_workspaces,
  upstream_profile_id text null, scoped_key_encrypted bytea null, scoped_key_upstream_id text null,
  status text not null check (status in ('pending','ready','failed','suspended')),
  last_error_code text null, provisioned_at timestamptz null, key_rotated_at timestamptz null,
  unique(workspace_id, upstream_profile_id))

social_accounts(
  id uuid pk, tenant_id uuid not null references tenants, platform text not null,
  provider text not null check (provider in ('upstream','native')),
  workspace_id uuid null references upstream_workspaces,
  upstream_account_id text null,
  login_method text null check (login_method in ('instagram_login','facebook_login')),
  platform_user_id text null, username text null, display_name text null,
  avatar_source_url text null,          -- internal; exposed only via relay
  status text not null check (status in ('connected','needs_reconnect','disconnected')),
  scope_areas text[] not null default '{}',
  credentials_encrypted bytea null,     -- native platforms only
  legacy_connection_id uuid null,       -- v1 platform_connections.id when imported (§4.6)
  settings jsonb not null default '{}',
  last_health jsonb null, last_synced_at timestamptz null,
  connected_at timestamptz, disconnected_at timestamptz null,
  unique(workspace_id, upstream_account_id))   -- where upstream_account_id is not null
-- index (tenant_id, platform, status)

connect_sessions(
  id uuid pk,                           -- internal only; used as callback_ref, never returned
  tenant_id uuid not null, platform text not null,
  connect_token_hash bytea not null unique,   -- public ctk_… (§8.2)
  launch_token_hash bytea not null unique,    -- for authorize_url /connect/go/{launch_token}
  mode text not null check (mode in ('headless','standard')),
  login_method text null, nonce_hash bytea not null,
  status text not null check (status in ('authorizing','awaiting_selection','completed','failed','expired','cancelled')),
  return_url text not null, reconnect_account_id uuid null, expected_username text null,
  requested_permissions text[] not null default '{}',
  temp_token_encrypted bytea null, connect_token_encrypted bytea null,
  facebook_user jsonb null,             -- sanitized {name, picture_source_url}
  page_options jsonb null,              -- cached [{option_ref, page_name, ig_username, ig_picture_source_url}]
  result_account_ids uuid[] not null default '{}',
  error_code text null, expires_at timestamptz not null,
  created_at timestamptz, completed_at timestamptz null)

tenant_platform_settings(
  tenant_id uuid, platform text, primary key (tenant_id, platform),
  enabled bool not null default true,
  facebook_login_features jsonb not null default '{}',   -- sparse tenant overrides, defaults = all true
  locked_features text[] not null default '{}',          -- operator lock (admin API only), wins over tenant
  default_timezone text not null default 'Asia/Tehran',
  retain_deleted_messages bool not null default false,   -- §13.3
  updated_at timestamptz)

tenant_connect_settings(
  tenant_id uuid pk, return_url_allowlist text[] not null default '{}', updated_at timestamptz)

media_assets(
  id uuid pk, tenant_id uuid not null, kind text not null check (kind in ('upload','external')),
  status text not null check (status in ('awaiting_upload','uploading','ready','failed','expired')),
  filename text, content_type text, size_bytes bigint,
  upstream_object_key text null, upstream_public_url text null,   -- internal only
  external_url text null, upload_token_hash bytea null,
  expires_at timestamptz, created_at timestamptz)

social_posts(
  id uuid pk, tenant_id uuid not null, external_ref text null, caption text null,
  status text, schedule_mode text check (schedule_mode in ('draft','now','at','queue')),
  scheduled_for timestamptz null, timezone text not null default 'Asia/Tehran',
  idempotency_key text null, options jsonb, metadata jsonb,
  created_at timestamptz, updated_at timestamptz,
  unique(tenant_id, external_ref))      -- where external_ref is not null
social_post_media(post_id uuid, media_asset_id uuid, sort_order int, primary key(post_id, sort_order))
social_post_overrides(post_id uuid, account_id uuid, caption text null, media_asset_ids uuid[] null,
  primary key(post_id, account_id))     -- per-account caption/media (§9.3)
social_publications(
  id uuid pk, post_id uuid references social_posts, account_id uuid references social_accounts,
  status text check (status in ('pending','scheduled','publishing','published','failed','cancelled')),
  upstream_post_id text null,
  upstream_idempotency_key uuid not null,   -- sent as Idempotency-Key (§11.2)
  x_request_id uuid not null,
  platform_post_id text null, platform_post_url text null,
  warnings text[] not null default '{}',    -- e.g. COLLABORATORS_DROPPED (§11.4)
  error_code text null, error_detail_internal text null,   -- raw upstream text, never exposed
  attempts int not null default 0, published_at timestamptz null)

automations(
  id uuid pk, tenant_id uuid not null, account_id uuid not null,
  upstream_automation_id text not null unique, trigger text not null, name text not null,
  is_active bool not null, created_at timestamptz, updated_at timestamptz)

webhook_ingress_events(
  event_id text pk,                     -- upstream event id (dedupe key)
  workspace_id uuid not null, event_type text not null, upstream_account_id text null,
  tenant_id uuid null, status text check (status in ('received','processed','ignored','quarantined','failed')),
  payload jsonb not null,               -- internal, retention 30 days
  received_at timestamptz, processed_at timestamptz null)

tenant_webhook_endpoints(
  tenant_id uuid pk, url text not null, secret_encrypted bytea not null,
  events text[] not null, is_active bool not null default true)
tenant_webhook_deliveries(
  id uuid pk, tenant_id uuid, event_id uuid, event_type text, payload jsonb,
  attempt int, status text, response_code int null, next_attempt_at timestamptz null, created_at timestamptz)

idempotency_records(
  tenant_id uuid, key text, route text, request_hash bytea,
  status_code int, response_body jsonb, created_at timestamptz,
  primary key (tenant_id, key, route))   -- TTL 24h via cleanup job

audit_log(id uuid pk, actor_type text, actor_id text, tenant_id uuid null,
          action text, target text, metadata jsonb, created_at timestamptz)
```

---

## 7. کلاینت داخلی upstream

### 7.1 Transport

- برای کل فرایند یک `httpx.AsyncClient` واحد با `limits=Limits(max_connections=100, max_keepalive_connections=20)` استفاده می‌شود. timeoutها: اتصال ۵ ثانیه، خواندن ۶۰ ثانیه، و برای `POST /v1/posts` با `publishNow` ۱۲۰ ثانیه.
- headerها **برای هر فراخوانی جدا** ساخته می‌شوند: `Authorization: Bearer <scoped key>`، `User-Agent: codenegar-social/<version>`، و در صورت نیاز `x-request-id` یا `Idempotency-Key`.
- `X-Request-Id` پاسخ (شناسهٔ لاگ upstream) و `X-RateLimit-Limit/Remaining/Reset` خوانده و در لاگ و metric ثبت می‌شوند.
- **لاگ‌برداری امن:** headerهای `Authorization`، `X-Temp-Token` و `X-Connect-Token` و هر پارامتری با نام `*token*`، `*secret*` یا `key` redact می‌شوند. بدنهٔ request و response فقط در سطح `DEBUG` و آن هم با redaction لاگ می‌شود.

### 7.2 Registry مسیرها (تنها منبع حقیقت)

```python
# infrastructure/upstream/zernio/endpoints.py
@dataclass(frozen=True)
class Endpoint:
    name: str
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str                                   # exactly as in the official spec
    auth: Literal["scoped", "master", "none"]
    idempotency: Literal["none", "x-request-id", "idempotency-key"] = "none"
    retry: Literal["safe", "with-key", "never"] = "safe"

POSTS_CREATE = Endpoint("posts.create", "POST", "/v1/posts", "scoped", "x-request-id", "with-key")
CONNECT_URL  = Endpoint("connect.url", "GET", "/v1/connect/{platform}", "scoped")
IG_SELECT_LIST = Endpoint("connect.ig_select.list", "GET", "/v1/connect/instagram/select-account", "scoped")
IG_SELECT_SAVE = Endpoint("connect.ig_select.save", "POST", "/v1/connect/instagram/select-account", "scoped", retry="never")
# ... full list in Appendix A
ALL: tuple[Endpoint, ...] = (...)
```

- **contract test** (`tests/contract/test_upstream_endpoints.py`): فایل `tests/contract/fixtures/upstream_openapi.yaml` را بارگذاری می‌کند. این snapshot رسمی spec است و در repo commit می‌شود. برای هر `Endpoint` در `ALL` بررسی می‌شود که (۱) جفت `(method, path)` در spec وجود داشته باشد، (۲) پارامترهای اجباری path و query را client بسازد، (۳) operation در spec با `deprecated: true` علامت نخورده باشد.
- **CI شبانه** (`upstream-spec-drift`): spec زنده را دانلود و با snapshot diff می‌گیرد. هر تغییری در مسیرهای مصرفی ما یک issue ایجاد می‌کند.
- هیچ رشتهٔ مسیر upstream بیرون از `endpoints.py` نوشته نمی‌شود. این قاعده را یک تست با grep روی `/v1/` در بقیهٔ فایل‌های پکیج اجرا می‌کند.

### 7.3 سیاست retry

| نوع | سیاست |
|---|---|
| GETها (`retry="safe"`) | حداکثر ۳ تلاش روی 429، 502، 503 و timeout، با رعایت `Retry-After` یا backoff نمایی همراه با jitter |
| `POST /v1/posts` | retry فقط با **همان** `Idempotency-Key` upstream (برابر `upstream_idempotency_key` همان publication، پنجرهٔ ۲۴ ساعته) و فقط روی خطای شبکه، timeout، 5xx، یا 409 `idempotency_conflict` (پس از `Retry-After`) |
| ارسال پیام و پاسخ به کامنت | `Idempotency-Key` (نگهداری ۲۴ ساعته در upstream). تکرار با همان کلید ایمن است. |
| private reply | **هرگز** retry نمی‌شود. پاسخ 502 با `privateReplyOutcome: unknown` به `OUTCOME_UNKNOWN` نگاشت می‌شود. |
| `select-account` (POST) | retry نمی‌شود (اجرا ممکن است نیمه‌کاره مانده باشد). کاربر از مرحلهٔ list دوباره شروع می‌کند. |

### 7.4 DTOها و mapperها

- `dto.py`: مدل‌های pydantic با `extra="ignore"` و فقط فیلدهایی که مصرف می‌کنیم. خطای parse به `UpstreamContractError` تبدیل می‌شود که لاگ و هشدار دارد و tenant فقط `503 SERVICE_UNAVAILABLE` می‌بیند.
- `mappers.py`: تبدیل DTO upstream به entity یا value object دامنه. **هیچ dict upstream از این لایه بیرون نمی‌رود.** mapperها مسئول ساختن Opaque Ref و Relay URL هم هستند.
- خطاهای upstream با شکل `{error, type, code, param, platform, platformError, details}` به `UpstreamError(status, type, code, param, retry_after, details, request_id)` تبدیل می‌شوند و بعد طبق جدول §12.3 به خطای دامنه نگاشت می‌شوند.

### 7.5 محدودیت نرخ

- برای هر workspace یک token bucket در Redis وجود دارد که بر اساس `X-RateLimit-Remaining` و `X-RateLimit-Reset` تنظیم می‌شود.
- **تقسیم عادلانه بین tenantها:** چون همهٔ tenantهای یک workspace سقف مشترک دارند، داخل bucket هر workspace یک سهم برای هر tenant (`UPSTREAM_TENANT_SHARE_PERCENT`، پیش‌فرض ۲۰٪ از ظرفیت) اعمال می‌شود تا یک tenant نتواند بقیه را گرسنه بگذارد. tenantی که از سهمش عبور کند `429 RATE_LIMITED` می‌گیرد، حتی اگر ظرفیت کلی workspace باقی مانده باشد.
- **سقف‌های خاص upstream:** خواندن کامنت‌های inbox (`GET /v1/inbox/comments` و `GET /v1/inbox/comments/{postId}`) سقف جداگانهٔ ۱۸۰۰ درخواست در ساعت برای هر team دارد. برای این گروه bucket جدا با همان تقسیم عادلانه وجود دارد و پاسخ‌های list کامنت ۶۰ ثانیه برای هر اکانت cache می‌شوند.
- سقف انتشار اینستاگرام فقط quota زندهٔ ۲۴ ساعته است (§11.3). هیچ سقف ساعتی‌ای که منبعی در spec upstream نداشته باشد به‌صورت محلی اعمال نمی‌شود.

---

## 8. اتصال اکانت (Connect)

### 8.1 حالت‌ها و روش‌های ورود

| | `instagram_login` (پیش‌فرض) | `facebook_login` (فقط با درخواست صریح) |
|---|---|---|
| مرحلهٔ انتخاب | ندارد. اکانت مستقیم ساخته می‌شود. | دارد: انتخاب Page متصل به اکانت اینستاگرام |
| headless (پیش‌فرض ما) | upstream به callback ما redirect می‌کند و `accountId` را می‌فرستد. | callback ما `step=select_account` به‌همراه `tempToken`، `connect_token`، `userProfile` و `profileId` می‌گیرد. انتخاب را endpointهای خودمان انجام می‌دهند. |
| standard | مثل headless (چون مرحلهٔ انتخابی وجود ندارد) | picker میزبانی‌شده توسط upstream نمایش داده می‌شود. **نشت برند دارد**، پس فقط با تأیید اپراتور فعال می‌شود. |
| قابلیت‌های FB-only | در دسترس نیستند | ads، catalog audio، paid partnership و comment likes |
| OAuth app اختصاصی (`oauthAppId`) | پشتیبانی می‌شود | upstream برای connectهایی که به picker ختم می‌شوند 400 برمی‌گرداند (طبق spec، Instagram via Facebook Login مثال همین حالت است) |

### 8.2 API عمومی

```http
POST /api/v2/social/connect-sessions
X-API-Key: ...
Accept-Language: fa
{
  "platform": "instagram",
  "mode": "headless",                      // optional, default headless
  "login_method": "instagram_login",       // optional, default instagram_login
  "return_url": "https://app.customer.com/integrations/instagram/done",
  "reconnect_account_id": null,            // optional uuid
  "expected_username": null,               // optional
  "permissions": ["publishing", "analytics", "comments", "messaging"]   // optional; default all
}
→ 201
{
  "connect_token": "ctk_9QhX…",            // ours, opaque; identifies this connect flow
  "status": "authorizing",
  "authorize_url": "https://api.<our-domain>/api/v2/social/connect/go/<launch_token>",
  "expires_at": "2026-11-13T10:15:00+03:30"
}
```

| Method | Path | احراز هویت | توضیح |
|---|---|---|---|
| `POST` | `/connect-sessions` | `X-API-Key` | شروع اتصال. خروجی `connect_token`. |
| `GET` | `/connect-sessions/{connect_token}` | `X-API-Key` | وضعیت: `authorizing`، `awaiting_selection`، `completed`، `failed`، `expired` یا `cancelled`. در حالت `completed` فیلد `account_ids` و در حالت `failed` فیلد `error_code` را دارد. |
| `GET` | `/connect-sessions/{connect_token}/pages` | `X-API-Key` | **فهرست Pageهای قابل انتخاب** (فقط برای `facebook_login`): `{"items": [{"option_ref": "pg_…", "page_name", "instagram_username", "instagram_picture_url"}]}`. در وضعیتی غیر از `awaiting_selection`، پاسخ `409 CONNECT_SESSION_INVALID` با `details.status` است. |
| `POST` | `/connect-sessions/{connect_token}/select` | `X-API-Key` | `{"option_refs": ["pg_…"]}`. انتخاب یک یا چند Page (حداکثر ۲۵). خروجی: `{status, account_ids, failed_options}`. |
| `DELETE` | `/connect-sessions/{connect_token}` | `X-API-Key` | لغو |
| `GET` | `/connect/go/{launch_token}` | **عمومی** | مرورگر کاربر نهایی این را باز می‌کند. ما با `302` به `authUrl` upstream redirect می‌کنیم، تا URL upstream هیچ‌وقت داخل بدنهٔ پاسخ API ما نباشد (§16). تا وقتی session در وضعیت `authorizing` است قابل استفاده است. |
| `GET` | `/connect/callback/{callback_ref}` | **عمومی** | فقط upstream آن را صدا می‌زند و با nonce محافظت می‌شود. `callback_ref` شناسهٔ داخلی session است و **نه** `connect_token`، چون این URL از صفحهٔ واسط upstream عبور می‌کند (§8.11). |

- **`connect_token`** با پیشوند `ctk_` و ۳۲ بایت تصادفی ساخته می‌شود. فقط هش SHA-256 آن ذخیره می‌شود، به tenant گره خورده است، و TTL آن همان TTL session (۱۵ دقیقه) است. توکن tenant دیگر یا منقضی‌شده، `404 CONNECT_SESSION_NOT_FOUND` یا `410 CONNECT_SESSION_EXPIRED` برمی‌گرداند.
- **`connect_token` به‌تنهایی مجوز نیست.** همهٔ endpointهای آن `X-API-Key` هم می‌خواهند. پس مشتری‌ای که UI انتخاب Page را در مرورگر می‌سازد باید فراخوانی‌ها را از backend خودش proxy کند (API key نباید در مرورگر باشد).
- `connect_token` upstream (و `tempToken`) فقط رمزشده در `connect_sessions` می‌ماند و هرگز بیرون نمی‌رود.

- `return_url` باید `https` باشد و با `tenant_connect_settings.return_url_allowlist` (origin یا prefix) تطبیق کند. در غیر این صورت `400 RETURN_URL_NOT_ALLOWED` برمی‌گردد. این جلوی open redirect را می‌گیرد.
- `permissions` به پارامتر `scopes` در upstream نگاشت می‌شود: `publishing→posting`، `analytics→analytics`، `comments→comments` و `messaging→messaging`. مقدار `ads` اینجا پذیرفته نمی‌شود و فقط از endpoint §8.10 قابل درخواست است.

### 8.3 دیاگرام‌ها

**instagram_login (headless)**

```mermaid
sequenceDiagram
  participant C as Tenant app (browser)
  participant API as Social API
  participant UP as Upstream
  participant IG as Instagram
  C->>API: POST /connect-sessions
  API->>UP: GET /v1/connect/instagram?profileId=P&headless=true&loginMethod=instagram_login&redirect_url=CB(callback_ref,nonce)&scopes=...
  UP-->>API: {authUrl}
  API-->>C: {connect_token, authorize_url=/connect/go/<launch_token>}
  C->>API: browser opens /connect/go/<launch_token>
  API-->>C: 302 authUrl
  C->>IG: user consents
  IG->>UP: OAuth code
  UP->>API: 302 CB?…&accountId=X  (may pass through upstream exit-notice page, see §8.11)
  API->>UP: GET /v1/accounts?profileId=P&platform=instagram (scoped key) → verify X
  API->>API: upsert social_account, session=completed
  API-->>C: 302 return_url?status=connected&connect_token=…&account_id=<uuid>
```

**facebook_login (headless)**

```mermaid
sequenceDiagram
  participant C as Tenant app
  participant API as Social API
  participant UP as Upstream
  C->>API: POST /connect-sessions {login_method: facebook_login}
  API->>UP: GET /v1/connect/instagram?...&loginMethod=facebook_login&headless=true
  Note over C,UP: user authorizes on Facebook
  UP->>API: 302 CB?step=select_account&tempToken&connect_token&userProfile&profileId
  API->>API: store tokens (encrypted), status=awaiting_selection
  API-->>C: 302 return_url?status=selection_required&connect_token=…
  C->>API: GET /connect-sessions/{connect_token}/pages
  API->>UP: GET /v1/connect/instagram/select-account?profileId=P  (X-Temp-Token, X-Connect-Token)
  API-->>C: items[{option_ref, page_name, instagram_username, instagram_picture_url(relay)}]
  C->>API: POST /connect-sessions/{connect_token}/select {option_refs}
  API->>UP: POST /v1/connect/instagram/select-account {profileId, pageIds} (X-Temp-Token)
  UP-->>API: {account | accounts[], failed[]}
  API-->>C: {status: completed, account_ids, failed_options}
```

### 8.4 الگوریتم پردازش callback

1. session با `callback_ref` (شناسهٔ داخلی) بارگذاری می‌شود و `nonce` با مقایسهٔ constant-time بررسی می‌شود. وضعیت باید `authorizing` باشد و session منقضی نشده باشد. در غیر این صورت redirect به `return_url?status=failed&error_code=CONNECT_SESSION_INVALID` (و اگر session اصلاً پیدا نشود، یک صفحهٔ خطای عمومی با برند Codenegar).
2. اگر پارامتر `error` وجود داشت: طبق جدول §8.6 نگاشت می‌شود، session به `failed` می‌رود و redirect با `error_code` خودمان انجام می‌شود. `error_message` و `platform_error*` upstream **فقط لاگ می‌شوند**.
3. اگر `step=select_account` بود: `tempToken` و `connect_token` **upstream** رمز و ذخیره می‌شوند (این توکن با `connect_token` ما فرق دارد و هرگز بیرون نمی‌رود). `userProfile` دو بار decode می‌شود (طبق spec دو بار encode شده است) و فقط نام و تصویر از آن نگه داشته می‌شود. وضعیت `awaiting_selection` می‌شود و redirect با `status=selection_required` انجام می‌شود.
4. در حالت موفق: `accountId` (یا `accountIds`) خوانده می‌شود و برای هر کدام وجود اکانت در `GET /v1/accounts?profileId=P&platform=instagram` بررسی می‌شود (L8). سپس upsert روی `social_accounts` انجام می‌شود. اگر همان `upstream_account_id` قبلاً برای همین tenant وجود داشت، رکورد refresh می‌شود و اکانت جدید ساخته نمی‌شود.
5. پارامتر `missing_permissions`، در صورت وجود، در `scope_areas` اکانت ثبت و در پاسخ به‌صورت `warnings` گزارش می‌شود.
6. اگر `error=code_already_redeemed` برگشت، شکست نیست. `GET /v1/accounts` بررسی می‌شود: اگر اکانت جدیدی در profile بود، session با موفقیت کامل می‌شود.
7. **هیچ پارامتر upstream به `return_url` منتقل نمی‌شود.** فقط `status`، `connect_token` (همان توکن ما که tenant از قبل دارد)، `account_id` و `error_code` منتقل می‌شوند.

### 8.5 مرحلهٔ انتخاب Page

- endpoint عمومی ما `GET /connect-sessions/{connect_token}/pages` است. بار اول `GET /v1/connect/instagram/select-account?profileId=P` با header `X-Temp-Token` (طبق توصیهٔ spec، token در query string نمی‌رود) و `X-Connect-Token` (توکن upstream) فراخوانی می‌شود. نتیجه در `connect_sessions.page_options` cache می‌شود و فراخوانی‌های بعدی از cache پاسخ می‌گیرند.
- endpoint عمومی ما برای ثبت انتخاب `POST /connect-sessions/{connect_token}/select` است.
- هر Page یک `option_ref` (نوع `pg`) می‌گیرد که به session گره خورده است. فقط این فیلدها برمی‌گردند: `page_name`، `instagram_username`، `instagram_picture_url` (به‌صورت relay).
- آرایهٔ خالی یعنی کاربر Page واجد شرایط ندارد. نتیجه: `CONNECT_NO_ELIGIBLE_PAGE`.
- `POST /v1/connect/instagram/select-account` با بدنهٔ `{"profileId": P, "pageIds": [...]}` (در حالت تک‌Page، `pageId`) فراخوانی می‌شود. نتیجهٔ `accounts[]` upsert و `failed[]` به `failed_options` نگاشت می‌شود.
- خطاهای این مرحله: 409 `account_mismatch` به `CONNECT_ACCOUNT_MISMATCH`، 429 به `RATE_LIMITED` (همراه با `Retry-After`)، 404 به `CONNECT_PAGE_NOT_FOUND`، و 422 (هیچ اکانتی وصل نشد) به `CONNECT_FAILED`. جزئیات مربوط به هر Page در `details.failed_options` می‌آید.
- عمر `connect_token` **upstream** حدود ۱۵ دقیقه است. پس TTL session (و `connect_token` ما) هم ۱۵ دقیقه است و بعد از آن `CONNECT_SESSION_EXPIRED` (410) برمی‌گردد.

### 8.6 نگاشت خطاهای redirect اتصال

| `error` در upstream | `error_code` ما | HTTP (در GET وضعیت session) |
|---|---|---|
| `oauth_denied` | `CONNECT_CANCELLED` | 400 |
| `personal_account_not_supported` | `CONNECT_PERSONAL_ACCOUNT_NOT_SUPPORTED` | 400 |
| `account_mismatch`، `reconnect_account_mismatch` | `CONNECT_ACCOUNT_MISMATCH` | 409 |
| `instagram_login_method_mismatch` | `CONNECT_LOGIN_METHOD_MISMATCH` | 409 |
| `no_facebook_pages`، `facebook_pages_error` | `CONNECT_NO_ELIGIBLE_PAGE` | 400 |
| `account_limit_exceeded`، `profile_limit_exceeded` | `ACCOUNT_LIMIT_REACHED` | 403 (همراه با هشدار به اپراتور) |
| `payment_required` | `SERVICE_UNAVAILABLE` | 503 (همراه با هشدار billing) |
| `profile_not_found`، `invalid_profile_id`، `access_denied` | `SERVICE_UNAVAILABLE` | 503 (همراه با هشدار binding) |
| `invalid_state`، `invalid_callback`، `invalid_request` | `CONNECT_FAILED` | 502 |
| `token_exchange_failed`، `connection_failed`، `internal_error` و هر مقدار ناشناخته | `CONNECT_FAILED` | 502 |
| `code_already_redeemed` | با reconcile بررسی می‌شود (§8.4، گام ۶) | — |

> spec صریحاً می‌گوید فهرست `error` کامل نیست. پس هر مقدار ناشناخته باید `CONNECT_FAILED` بشود و تطبیق کامل و exhaustive روی آن انجام نشود.

### 8.7 اتصال مجدد (reconnect)

- `reconnect_account_id` به `reconnectAccountId` در upstream (شناسهٔ upstream همان اکانت) نگاشت می‌شود. اگر `expected_username` داده نشده باشد، `username` فعلی اکانت به‌صورت خودکار به `expectedUsername` تبدیل می‌شود تا کاربر اشتباهاً اکانت دیگری را وصل نکند.
- تغییر روش ورود (`instagram_login` به `facebook_login` یا برعکس) با reconnect ممکن نیست و upstream `instagram_login_method_mismatch` برمی‌گرداند. راه درست: disconnect و بعد اتصال تازه. خطای ما برای این حالت `CONNECT_LOGIN_METHOD_MISMATCH` است و پیامش همین راه را توضیح می‌دهد.

### 8.8 قطع اتصال (disconnect)

- `DELETE /api/v2/social/accounts/{id}`: ابتدا `DELETE /v1/accounts/{upstream_id}` فراخوانی و بعد `status=disconnected` ثبت می‌شود.
- upstream یک مهلت یک‌ساعته دارد: اتصال مجدد همان اکانت در این مدت، شناسه و پست‌های زمان‌بندی‌شده را حفظ می‌کند. publicationهای `scheduled` ما در این مهلت دست نمی‌خورند. اگر پس از مهلت اکانت برنگشت، با کد `ACCOUNT_DISCONNECTED` به `failed` می‌روند.
- اگر upstream 404 برگرداند (اکانت از قبل قطع شده)، همین نتیجه موفقیت تلقی می‌شود (idempotent).

### 8.9 همگام‌سازی چرخهٔ عمر اکانت

- **webhookها:** `account.connected`، `account.disconnected` (وضعیت به `needs_reconnect` یا `disconnected` می‌رود، بسته به اینکه `disconnectionType` مقدار `unintentional` داشته باشد یا `intentional`)، `account.permissions_changed` و `account.rate_limited`.
- **reconcile دوره‌ای:** هر ۱۵ دقیقه برای هر tenant، `GET /v1/accounts?profileId=P` با کلید scoped فراخوانی می‌شود. اکانت‌های گم‌شده، تغییر username و تغییر وضعیت اصلاح می‌شوند.
- **سلامت:** هر روز `GET /v1/accounts/health?profileId=P` فراخوانی و نتیجه در `last_health` ذخیره می‌شود. endpoint عمومی `GET /accounts/{id}/health` داده را زنده از `GET /v1/accounts/{id}/health` می‌خواند و این فیلدها را برمی‌گرداند:

```json
{
  "status": "healthy | warning | error",
  "token_valid": true,
  "can_publish": true, "can_read_inbox": true, "can_read_analytics": true,
  "issues": [{"code": "PERMISSION_MISSING", "message": "…"}],
  "recommended_action": "none | reconnect | grant_permissions"
}
```

  `issues` و `recommendations` در upstream متن آزاد هستند، پس به کدهای خودمان نگاشت می‌شوند و متن upstream هرگز برنمی‌گردد.

- **ترمیم webhook:** اپراتور می‌تواند `POST /v1/accounts/{id}/webhook-subscription` را صدا بزند. این کار فقط از طریق API ادمین ممکن است، چون subscription حذف و دوباره ساخته می‌شود و ممکن است رویدادهایی در این فاصله از دست بروند.

### 8.10 اتصال تبلیغات (فقط با Facebook Login)

`POST /api/v2/social/accounts/{id}/ads-connection` با `{"return_url": "..."}`:
- اگر اکانت `facebook_login` نباشد: `400 FEATURE_REQUIRES_FACEBOOK_LOGIN`.
- اگر قابلیت `ads` برای tenant غیرفعال باشد: `400 FEATURE_DISABLED_FOR_TENANT`.
- `GET /v1/connect/instagram/ads?profileId=P&accountId=X&redirect_url=CB` فراخوانی می‌شود. نتیجه یا `authorize_url` است (به همان شکل `/connect/go/{launch_token}` در §8.2، تا URL upstream بیرون نرود) یا `already_connected: true`.

> مسیر `POST /v1/connect/connect-ads` که در راهنمای اولیه آمده بود **در spec وجود ندارد**. مسیر درست `GET /v1/connect/{platform}/ads` است.

### 8.11 white-label: محدودیت‌های شناخته‌شده و تست پذیرش

1. **صفحهٔ واسط (exit notice) upstream:** طبق spec، وقتی `redirect_url` یک آدرس http(s) روی دامنهٔ دیگری باشد، **هر redirect** اول به `https://zernio.com/connect/continue?to=<URL>` می‌رود. این صفحه سایت مقصد را نام می‌برد و با یک کلیک ادامه می‌دهد. این صفحه برند upstream را به کاربر نهایی نشان می‌دهد و **ریسک باز R-1** است (§23). گزینه‌ها:
   (الف) پرسیدن از upstream دربارهٔ whitelist کردن دامنهٔ ما یا custom domain در پلن enterprise.
   (ب) در اپ موبایل، استفاده از custom scheme، که طبق spec از این صفحه عبور نمی‌کند.
   (ج) پذیرفتن آگاهانهٔ ریسک.
   **تا تصمیم اپراتور، go-live ممنوع است.**
2. **نام اپ در صفحهٔ رضایت Meta:** به‌طور پیش‌فرض نام اپ upstream نمایش داده می‌شود. راه‌حل استفاده از OAuth app اختصاصی خودمان است (`oauthAppId`)، که اپ Meta با App Review برای مجوزهای `instagram_business_*` می‌خواهد. مدیریت این اپ در سند پنل آمده است. محدودیت: با `facebook_login` قابل استفاده نیست (§8.1).
3. **welcome screen upstream** با `headless=true` ترکیب نمی‌شود. چون پیش‌فرض ما headless است، استفاده نمی‌شود. اگر برای حالت standard نیاز شد، از طریق پنل و با برند Codenegar تنظیم می‌شود.

**تست پذیرش در staging** (چک‌لیست دستی، که نتیجه‌اش با screenshot در PR ثبت می‌شود): هر hop اتصال برای هر دو روش ورود ثبت می‌شود. هیچ hopی نباید برند upstream را نشان دهد، مگر مواردی که در R-1 صریحاً پذیرفته شده‌اند.

---

## 9. سطح API عمومی یکپارچه

### 9.1 قواعد طراحی

- پیشوند همهٔ مسیرها `/api/v2/social` است و احراز هویت با `X-API-Key`.
- نام فیلدها `snake_case` و **مستقل از upstream** هستند (برای مثال `caption` به جای `content` و `catalog_audio` به جای `audioConfiguration`).
- منابع خودمان (اکانت، پست، مدیا و automation) شناسهٔ UUID دارند. connect session با `connect_token` شناخته می‌شود. اشیای upstream با Opaque Ref شناخته می‌شوند.
- زمان‌های **خروجی** همیشه ISO 8601 با offset هستند. در **ورودی**، تنها استثنا `schedule.at` است که می‌تواند offset نداشته باشد و آن‌وقت با `schedule.timezone` تفسیر می‌شود (§9.3).
- صفحه‌بندی با `?limit=&cursor=` و پاسخ `{"items": [...], "next_cursor": "..."}` انجام می‌شود. cursor همیشه opaque و رمزشده است.
- هر request body یک مدل pydantic با `model_config = ConfigDict(extra="forbid")` است. **`dict`، `Any` و `Json` در پارامتر route ممنوع است.**
- هر response با یک presenter ساخته می‌شود و فیلدهای URL از نوع `RelayUrl` هستند.
- عملیات نوشتنی که ممکن است تکرار شوند header اختیاری `Idempotency-Key` می‌پذیرند (§11.2).
- endpointهای وابسته به Facebook Login در OpenAPI با `x-requires-facebook-login: true` و متن دوزبانه علامت می‌خورند.

### 9.2 فهرست endpointها

> ستون «FB» یعنی این endpoint یا فیلد نیازمند اتصال با Facebook Login است. ستون «upstream» به ردیف پیوست A اشاره می‌کند.

**پلتفرم‌ها و تنظیمات**

| Method | Path | توضیح | FB | upstream |
|---|---|---|---|---|
| GET | `/platforms` | پلتفرم‌های فعال برای tenant، ماتریس قابلیت و روش‌های ورود | | — |
| GET | `/settings/instagram` | `facebook_login_features`، `locked_features` (فقط‌خواندنی)، `default_timezone` و `retain_deleted_messages` (§15) | | — |
| PUT | `/settings/instagram` | به‌روزرسانی (opt-out). قابلیت قفل‌شده توسط اپراتور را نمی‌توان فعال کرد. | | — |
| GET/PUT/DELETE | `/settings/publishing-queue` | اسلات‌های صف انتشار tenant: `{timezone, slots: [{day_of_week, time}]}` (§11.1) | | B18 |

**اتصال و اکانت‌ها**

| Method | Path | توضیح | FB | upstream |
|---|---|---|---|---|
| POST | `/connect-sessions` | شروع اتصال. خروجی `connect_token` و `authorize_url` (§8.2) | | A1 |
| GET/DELETE | `/connect-sessions/{connect_token}` | وضعیت و لغو | | — |
| GET | `/connect-sessions/{connect_token}/pages` | فهرست Pageهای قابل انتخاب (§8.5) | ✓ | A2 |
| POST | `/connect-sessions/{connect_token}/select` | ثبت انتخاب Page (§8.5) | ✓ | A3 |
| GET | `/connect/go/{launch_token}` | **عمومی.** redirect مرورگر به صفحهٔ مجوز | | — |
| GET | `/accounts` | فیلتر `platform` و `status` | | A6 |
| GET | `/accounts/{id}` | | | A6 |
| PATCH | `/accounts/{id}` | `display_name` (برای native: credentials و settings) | | A7 |
| DELETE | `/accounts/{id}` | §8.8 | | A8 |
| POST | `/accounts/{id}/reconnect` | ساخت connect session با `reconnect_account_id` | | A1 |
| GET | `/accounts/{id}/health` | §8.9 | | A9 |
| POST | `/accounts/{id}/ads-connection` | §8.10 | ✓ | A4 |
| GET | `/accounts/{id}/publishing-quota` | `{used, limit, window_seconds, resets_at?}` | | B6 |

**مدیا (§14)**

| Method | Path | توضیح |
|---|---|---|
| POST | `/media` | `{filename, content_type, size_bytes}` برای آپلود، یا `{source_url}` برای URL خارجی. خروجی: `{media_id, upload_url?, upload_expires_at?}` |
| PUT | `/media/{id}/content` | آپلود بایت‌ها با توکن امضاشده. stream مستقیم به upstream بدون ذخیره در دیسک. |
| GET | `/media/{id}` | وضعیت و `preview_url` (relay) |
| POST | `/media/validate` | `{source_url}` و اعتبارسنجی upstream (B12) |
| GET | `/media/r/{relay_token}` | **عمومی.** stream مدیا (§14.3) |

**پست‌ها (§11)**

| Method | Path | توضیح | FB |
|---|---|---|---|
| POST | `/posts` | ساخت (draft، now یا at). اختیاری: `Idempotency-Key`. | فیلدهای علامت‌دار |
| POST | `/posts/validate` | dry-run (B11) | |
| GET | `/posts` | فیلترها: `account_id`، `status`، `from` و `to` | |
| GET | `/posts/{id}` | شامل publicationها | |
| PATCH | `/posts/{id}` | فقط در وضعیت `draft` یا `scheduled` | |
| DELETE | `/posts/{id}` | `draft`، `scheduled`، `failed` و `cancelled`. پست منتشرشدهٔ اینستاگرام: `409 POST_STATE_CONFLICT` | |
| POST | `/posts/{id}/retry` | فقط برای `failed` یا `partially_published` | |

**اکسترای اینستاگرام**

| Method | Path | توضیح | FB |
|---|---|---|---|
| GET | `/accounts/{id}/instagram/audio` | `?query=&type=music\|original_sound` | ✓ (catalog_audio) |
| GET | `/accounts/{id}/instagram/audio/{audio_id}` | تازه‌سازی پیش‌نمایش و اعتبارسنجی قبل از انتشار زمان‌بندی‌شده | ✓ |
| GET | `/accounts/{id}/instagram/stories` | استوری‌های فعال | |
| GET | `/accounts/{id}/instagram/stories/{story_ref}/insights` | شامل `data_source: live\|cached\|unavailable` (نگاشت `source`) و یادداشت کف حریم خصوصی: اعداد زیر ۵ ممکن است ۰ باشند | |
| GET/PUT/DELETE | `/accounts/{id}/instagram/ice-breakers` | حداکثر ۴ مورد، هر کدام ≤ ۸۰ کاراکتر | |
| GET | `/accounts/{id}/contacts/{contact_ref}/follow-status` | `is_follower` می‌تواند `null` باشد، به معنای «نامعلوم» (هرگز «دنبال نمی‌کند»). در این حالت `unavailable_reason: "consent_required"` هم برمی‌گردد (کاربر تا وقتی پیام نداده، رابطهٔ follow قابل خواندن نیست). | |

**Analytics**

| Method | Path | upstream |
|---|---|---|
| GET | `/analytics/posts` | `?account_id=&from=&to=&sort=` (B13) |
| GET | `/analytics/posts/{post_id}` | (B13) |
| GET | `/accounts/{id}/analytics/insights` | `?metrics=&from=&to=&breakdown=&series=daily\|total` (B14) |
| GET | `/accounts/{id}/analytics/followers` | تاریخچهٔ دنبال‌کننده (B15) |
| GET | `/accounts/{id}/analytics/demographics` | (B16) |
| GET | `/accounts/{id}/analytics/online-followers` | (B17) |

**Inbox (پیام مستقیم)**

| Method | Path | توضیح |
|---|---|---|
| GET | `/accounts/{id}/conversations` | `?status=active\|archived&cursor&limit` |
| GET | `/accounts/{id}/conversations/{cv_ref}` | |
| PATCH | `/accounts/{id}/conversations/{cv_ref}` | `{"status": "archived"}` |
| POST | `/accounts/{id}/conversations/{cv_ref}/read` | علامت خوانده‌شده و ارسال seen |
| GET | `/accounts/{id}/conversations/{cv_ref}/messages` | `?order=asc\|desc` |
| POST | `/accounts/{id}/conversations/{cv_ref}/messages` | `Idempotency-Key`. متن، پیوست، quick replies، دکمه‌ها، کارت محصول، `human_agent` |
| POST/DELETE | `/accounts/{id}/conversations/{cv_ref}/messages/{msg_ref}/reactions` | `{"emoji": "❤️"}` |

**کامنت‌ها**

| Method | Path | توضیح | FB |
|---|---|---|---|
| GET | `/accounts/{id}/commented-posts` | پست‌هایی که کامنت دارند | |
| GET | `/accounts/{id}/platform-posts/{pp_ref}/comments` | `?reply_to=cmt_…` | |
| POST | `/accounts/{id}/platform-posts/{pp_ref}/comments` | کامنت جدید یا reply (`reply_to`). `Idempotency-Key`. | |
| DELETE | `/accounts/{id}/comments/{cmt_ref}` | | |
| POST/DELETE | `/accounts/{id}/comments/{cmt_ref}/hide` | | |
| POST | `/accounts/{id}/comments/{cmt_ref}/private-reply` | یک بار برای هر کامنت و فقط تا ۷ روز | |
| POST/DELETE | `/accounts/{id}/comments/{cmt_ref}/like` | محدودیت انتشار در upstream دارد | ✓ (comment_likes) |

**Automationها** (comment-to-DM، story reply، story mention و live comment)

| Method | Path | توضیح |
|---|---|---|
| GET/POST | `/accounts/{id}/automations` | |
| GET/PATCH/DELETE | `/automations/{automation_id}` | |
| GET | `/automations/{automation_id}/logs` | `?status=sent\|failed\|skipped\|gated\|pending` |

**Webhook خروجی tenant (§13.4)**

| Method | Path | توضیح |
|---|---|---|
| GET/PUT/DELETE | `/webhook-endpoint` | `{url, events[]}`. secret فقط یک بار برمی‌گردد. |
| POST | `/webhook-endpoint/rotate-secret` | |
| POST | `/webhook-endpoint/test` | |
| GET | `/webhook-endpoint/deliveries` | |

### 9.3 نمونهٔ schema پست (اینستاگرام)

```json
{
  "account_ids": ["8c1f…"],
  "caption": "Golden hour at the pier #photography",
  "media": [{"media_id": "d2a9…"}, {"url": "https://cdn.customer.com/clip.mp4", "type": "video"}],
  "schedule": {"mode": "at", "at": "2026-12-01T09:00:00", "timezone": "Asia/Tehran"},
  "overrides": [{"account_id": "8c1f…", "caption": "Alternate caption", "media": [{"media_id": "…"}]}],
  "instagram": {
    "format": "auto | story",
    "share_to_feed": true,
    "collaborators": ["partner_brand"],
    "user_tags": [{"username": "friend", "x": 0.5, "y": 0.4, "media_index": 0}],
    "trial": {"graduation": "manual | performance"},
    "cover": {"offset_ms": 1500} ,
    "cover_image": {"media_id": "…"},
    "original_audio_name": "My sound",
    "catalog_audio": {"audio_id": "4828…", "audio_volume": 80, "video_volume": 100},
    "mute_audio": false,
    "ai_generated": false,
    "paid_partnership": {"enabled": true, "sponsors": ["brandpartner"]},
    "comments_enabled": true,
    "location_page_id": "105890561436614",
    "first_comment": "Link in bio"
  },
  "external_ref": "order-123",
  "metadata": {"campaign": "nov"}
}
```

| فیلد ما | فیلد upstream (`platformSpecificData` یا ریشه) | FB |
|---|---|---|
| `caption` | `content` | |
| `media[]` | `mediaItems[{url,type}]` (URL داخلی که از `media_id` resolve می‌شود) | |
| `schedule.mode=now` | `publishNow: true` | |
| `schedule.mode=at` + `at` + `timezone` | `scheduledFor` + `timezone` (پیش‌فرض `Asia/Tehran`) | |
| `schedule.mode=draft` | فقط در دیتابیس ما ذخیره می‌شود و به upstream نمی‌رود (§11.1). | |
| `schedule.mode=queue` (+ `queue_id` اختیاری) | `queuedFromProfile` = profile همان tenant (+ `queueId`). `scheduledFor` فرستاده نمی‌شود، چون upstream می‌گوید استفاده از `next-slot` در `scheduledFor` قفل صف را دور می‌زند. | |
| `overrides[].caption` / `overrides[].media` | `platforms[].customContent` / `platforms[].customMedia` همان اکانت | |
| `instagram.format=story` | `contentType: "story"` | |
| `share_to_feed` | `shareToFeed` | |
| `collaborators` | `collaborators` | |
| `user_tags` | `userTags[{username,x,y,mediaIndex}]` | |
| `trial.graduation` | `trialParams.graduationStrategy` (`MANUAL` یا `SS_PERFORMANCE`) | |
| `cover.offset_ms` | `thumbOffset` | |
| `cover_image` | `instagramThumbnail` | |
| `original_audio_name` | `audioName` | |
| `catalog_audio` | `audioConfiguration{audioId,audioVolume,videoVolume}` | ✓ |
| `mute_audio` | `muteAudio` | |
| `ai_generated` | `isAiGenerated` | |
| `paid_partnership.enabled` | `isPaidPartnership` | ✓ |
| `paid_partnership.sponsors` | `brandedContentSponsors` | ✓ |
| `comments_enabled` | `commentsEnabled` | |
| `location_page_id` | `locationId` | |
| `first_comment` | `firstComment` | |
| `metadata` | `metadata` (کلیدهای `usageCounted`، `usageRefunded` و `hidden` ممنوع هستند) | |

**قواعد `timezone`:**
- اگر `schedule.timezone` فرستاده نشود، `default_timezone` تنظیمات tenant استفاده می‌شود که پیش‌فرضش `Asia/Tehran` است. اگر tenant آن را عوض نکرده باشد، نتیجه همیشه `Asia/Tehran` است، نه UTC.
- اگر `schedule.at` offset یا `Z` داشته باشد، همان لحظهٔ مطلق ملاک است و `timezone` فقط ذخیره و echo می‌شود (رفتار upstream). OpenAPI این را صریحاً توضیح می‌دهد.
- در پاسخ، `scheduled_for` همیشه با offset و `timezone` مؤثر برمی‌گردد.

**فیلدهایی که عمداً پشتیبانی نمی‌شوند:** `tags`، `hashtags`، `mentions` و `crosspostingEnabled` (در upstream فقط ذخیره می‌شوند و روی انتشار اثری ندارند. hashtag باید داخل `caption` باشد). `recycling` در این نسخه پشتیبانی نمی‌شود و در صورت نیاز در نسخهٔ بعد با نگاشت `RecyclingConfig` (`gap`، `gapFreq`، `expireCount`، `expireDate`، `contentVariations`) اضافه می‌شود. فرستادن این فیلدها به خاطر `extra="forbid"` خطای `422` می‌دهد.

### 9.4 schema automation (نگاشت)

| فیلد ما | upstream |
|---|---|
| `trigger`: `comment\|story_reply\|story_mention\|live_comment` | `trigger` |
| `target`: `{"platform_post_ref": "pp_…"}` یا `{"post_id": "<our uuid>"}` یا `null` (کل اکانت) | `platformPostId` / `postId` (شناسهٔ upstream پستی که از طریق ما ساخته شده) |
| `keywords`، `exclude_keywords`، `match_mode`، `typo_tolerance` | `keywords`، `excludeKeywords`، `matchMode`، `typoTolerance` |
| `dm.message`، `dm.variations`، `dm.buttons`، `dm.product_card`، `dm.quick_replies`، `dm.media`، `dm.delay_seconds` | `dmMessage`، `dmMessageVariations`، `buttons`، `template`، `quickReplies`، `dmMedia`، `dmDelaySeconds` |
| `public_reply.message`، `.variations`، `.delay_seconds`، `.policy` | `commentReply`، `commentReplyVariations`، `commentReplyDelaySeconds`، `publicReplyPolicy` |
| `also_match_in_dms` | `alsoMatchInDms` |
| `audience{follower_status, min_follower_count, when_unknown, tap_to_unlock}` | `audience{followerStatus, minFollowerCount, whenUnknown, tapToUnlock}` |
| `follow_gate{message, button_label, profile_button_label, not_following_message}` | `followGate{...}` |
| `repeat_policy{mode, cooldown_hours}`، `dedupe_same_text_hours` | `repeatPolicy`، `dedupeSameTextHours` |
| `link_tracking`، `click_tag` | `linkTracking`، `clickTag` |
| `comment_actions{like (FB), hide}` | `actions{likeComment, hideComment}` |
| `is_active` | `isActive` |

> payload دکمه‌های postback را tenant تعیین می‌کند. پیشوندهای رزروشدهٔ upstream (که با نام برند شروع می‌شوند، مثل `<vendor>:workflow:`) در validator **رد می‌شوند**.

### 9.5 schema پیام و کامنت (خروجی)

```json
// Conversation
{"ref": "cv_…", "account_id": "…", "contact": {"ref": "ct_…", "username": "…", "name": "…",
 "picture_url": "<relay>", "is_follower": true, "is_following": false, "follower_count": 1200, "is_verified": false},
 "status": "active", "unread_count": 2, "last_message_at": "…", "last_message_preview": "…"}

// Message
{"ref": "msg_…", "direction": "inbound|outbound", "text": "…",
 "attachments": [{"type": "image|video|audio|file", "url": "<relay>"}],
 "reactions": [{"emoji": "❤️", "by": "contact|account"}], "sent_at": "…", "status": "sent|delivered|read|failed|deleted"}

// Comment
{"ref": "cmt_…", "post_ref": "pp_…", "parent_ref": null, "author": {"ref": "ct_…", "username": "…"},
 "text": "…", "is_hidden": false, "like_count": 3, "reply_count": 1, "created_at": "…"}
```

---

## 10. قواعد اعتبارسنجی

همهٔ قواعد زیر **محلی و قبل از فراخوانی upstream** اجرا می‌شوند. خطا با `422 VALIDATION_FAILED` و `details.fields[{field, issue, limit?}]` برمی‌گردد. کد `issue` پایدار و انگلیسی است و ترجمه‌اش در `message` می‌آید.

### 10.1 پست اینستاگرام

| قاعده | issue |
|---|---|
| حداقل یک مدیا لازم است (اینستاگرام پست فقط‌متنی ندارد) | `media.required` |
| `caption` حداکثر ۲۲۰۰ کاراکتر | `caption.too_long` |
| فید: ۱ تصویر یا ۱ ویدیو. carousel: ۲ تا `INSTAGRAM_MAX_CAROUSEL_ITEMS` آیتم (تصویر و ویدیو مخلوط). استوری: دقیقاً ۱ مدیا. راهنما سقف carousel را ۱۰ می‌گوید ولی schema زندهٔ upstream ۲۰. پیش‌فرض ۱۰ است تا در staging تأیید شود (R-10). | `media.count_invalid` |
| فرمت تصویر JPEG یا PNG. حجم بالای ۸MB رد **نمی‌شود**، چون upstream خودکار فشرده می‌کند. فقط warning `media.will_be_compressed` در پاسخ می‌آید. | `media.unsupported_format` |
| ویدیو MP4 یا MOV. بالاتر از سقف اینستاگرام (فید و reel ۳۰۰MB، استوری ۱۰۰MB) رد نمی‌شود و warning `media.will_be_compressed` می‌گیرد. ویدیوی بالای ۲۰۰MB ممکن است فشرده نشود، پس warning `media.may_not_be_compressed` می‌گیرد. سقف سخت فقط ۵GB (سقف آپلود upstream) است. | `media.unsupported_format` / `media.too_large` (فقط بالای ۵GB) |
| `mute_audio: true` برای ویدیوی بالای ۲۰۰MB (upstream نمی‌تواند صدا را حذف کند و انتشار شکست می‌خورد) | `instagram.mute_audio.video_too_large` |
| `caption` روی استوری: اینستاگرام کپشن استوری را نشان نمی‌دهد. رد نمی‌شود، ولی warning `instagram.story.caption_not_shown` می‌گیرد. | (warning) |
| `collaborators` حداکثر ۳ مورد و نه برای استوری | `instagram.collaborators.*` |
| `user_tags`: در تصویر `x` و `y` بین ۰ و ۱ لازم است. `media_index` داخل محدودهٔ مدیا باشد. | `instagram.user_tags.*` |
| `paid_partnership.sponsors` حداکثر ۲ مورد و نه برای استوری | `instagram.paid_partnership.*` |
| `location_page_id` عددی باشد و نه برای استوری | `instagram.location_page_id.*` |
| `first_comment` نه برای استوری | `instagram.first_comment.story_not_supported` |
| `catalog_audio` فقط برای reel (تک‌ویدیو، نه استوری و نه carousel). volumeها بین ۰ و ۱۰۰. | `instagram.catalog_audio.*` |
| `share_to_feed` و `trial` فقط برای reel | `instagram.reel_only` |
| `cover.offset_ms` بزرگ‌تر یا مساوی صفر | `instagram.cover.invalid` |
| `schedule.at` در آینده (در گذشته یعنی انتشار فوری، که فقط با `mode=now` مجاز است). timezone نام IANA معتبر باشد. `mode=queue` فقط وقتی مجاز است که tenant صف تعریف کرده باشد. | `schedule.*` |
| `overrides[].account_id` باید جزو `account_ids` همین پست باشد. هر override همان قواعد مدیا و کپشن را دارد. | `overrides.*` |
| URL خارجی مدیا: فقط `https`، بدون لینک‌های اشتراک‌گذاری Drive، Dropbox، OneDrive و iCloud، و میزبان غیرخصوصی | `media.url_not_direct` / `media.url_not_allowed` |

### 10.2 Inbox و کامنت

| قاعده | issue |
|---|---|
| quick replies حداکثر ۱۳ مورد. عنوان حداکثر ۲۰ کاراکتر. با `buttons` ناسازگار است. | `quick_replies.*` |
| buttons بین ۱ و ۳. عنوان حداکثر ۲۰ کاراکتر. نوع `phone` در اینستاگرام ممنوع است. | `buttons.*` |
| کارت محصول (generic template): حداکثر ۱۰ element، عنوان حداکثر ۸۰ کاراکتر، حداکثر ۳ دکمهٔ `url` یا `postback`. با `buttons` ناسازگار است. | `product_card.*` |
| پیوست: تصویر PNG یا JPEG حداکثر ۸MB. ویدیو MP4، OGG، AVI، MOV یا WEBM حداکثر ۲۵MB. صدا AAC، M4A، WAV یا MP4 حداکثر ۲۵MB. فایل PDF حداکثر ۲۵MB. | `attachment.*` |
| ice breakers: حداکثر ۴ مورد، هر کدام ≤ ۸۰ کاراکتر | `ice_breakers.*` |
| private reply: کامنت حداکثر ۷ روز قدمت داشته باشد (اگر زمانش معلوم باشد) | `private_reply.window_expired` |
| `human_agent: true` فقط بعد از پنجرهٔ ۲۴ ساعته و تا ۷ روز | `human_agent.*` |

### 10.3 Automation

| قاعده | issue |
|---|---|
| در اینستاگرام `dm.message` اجباری است. با `buttons` غیرخالی، حداکثر ۶۴۰ کاراکتر. | `dm.message.*` |
| `story_mention`: `keywords` خالی باشد و `target` تعیین نشده باشد | `trigger.story_mention.*` |
| `also_match_in_dms` حداقل یک keyword لازم دارد | `also_match_in_dms.requires_keywords` |
| `repeat_policy.cooldown_hours` فقط همراه با `every_comment` | `repeat_policy.*` |
| `dm.delay_seconds` حداکثر ۸۶۴۰۰ | `dm.delay_seconds.*` |
| `public_reply.variations` حداکثر ۵ مورد | `public_reply.variations.*` |
| `audience.tap_to_unlock` با `follower_status` غیر از `any` و با `min_follower_count` ناسازگار است. در این حالت `when_unknown` نادیده گرفته می‌شود (طبق spec). | `audience.tap_to_unlock.conflict` |
| `follow_gate.message` حداکثر ۶۴۰ کاراکتر | `follow_gate.message.too_long` |
| PATCH با `audience` بدون `tap_to_unlock` آن را پاک می‌کند، پس presenter ما همیشه مقدار فعلی را صریحاً می‌فرستد | — |

### 10.4 Analytics

| قاعده | issue / خطا |
|---|---|
| در account insights فقط متریک `reach` حالت `series=daily` را پشتیبانی می‌کند. بقیهٔ متریک‌ها فقط `series=total` دارند. | `analytics.series_not_supported` |
| demographics فقط برای اکانت با حداقل ۱۰۰ follower در دسترس است. پاسخ upstream به `422 INSUFFICIENT_AUDIENCE` نگاشت می‌شود. | `INSUFFICIENT_AUDIENCE` |
| بازهٔ `from`/`to` معتبر باشد و `from <= to`. | `analytics.range_invalid` |

**warningها:** در پاسخ‌های نوشتنی (پست، مدیا) یک آرایهٔ `warnings: [{code, message}]` می‌آید. `code` پایدار و انگلیسی است و `message` بر اساس `Accept-Language` ترجمه می‌شود. warning هرگز جای خطا را نمی‌گیرد: هر چیزی که منجر به شکست انتشار شود باید خطای validation باشد.

---

## 11. خط انتشار پست

### 11.1 وضعیت‌ها

```mermaid
stateDiagram-v2
  [*] --> draft: mode=draft
  [*] --> scheduled: mode=at / mode=queue
  [*] --> publishing: mode=now
  draft --> scheduled: PATCH schedule
  draft --> publishing: PATCH mode=now
  scheduled --> publishing: upstream fires / native defer job
  scheduled --> cancelled: DELETE
  publishing --> published: all publications published
  publishing --> partially_published: some failed
  publishing --> failed: all failed
  failed --> publishing: POST retry
  partially_published --> publishing: POST retry (failed ones)
```

- **draft فقط در دیتابیس ما ذخیره می‌شود** و هیچ request به upstream نمی‌فرستد. این کار coupling را کم و PATCH پیش‌نویس را ساده می‌کند.
- **scheduled در اینستاگرام:** یک request `POST /v1/posts` با `scheduledFor` و `timezone` فرستاده می‌شود و upstream زمان انتشار را مدیریت می‌کند. `upstream_post_id` ذخیره می‌شود. ویرایش با `PUT /v1/posts/{id}` و لغو با `DELETE /v1/posts/{id}` انجام می‌شود.
- **queue در اینستاگرام:** `POST /v1/posts` با `queuedFromProfile` (و در صورت وجود `queueId`) فرستاده می‌شود. زمان واقعی را upstream تعیین می‌کند و از پاسخ در `scheduled_for` ذخیره می‌شود. اسلات‌ها از `/settings/publishing-queue` مدیریت می‌شوند (B18). برای پلتفرم‌های native، `mode=queue` در این نسخه `400 CAPABILITY_NOT_SUPPORTED` می‌دهد.
- **scheduled در پلتفرم‌های native:** قابلیت جدید v2 است (v1 اصلاً scheduling ندارد). با job Arq و `_defer_until=scheduled_for` اجرا می‌شود. لغو، job را بی‌اثر می‌کند (job قبل از اجرا وضعیت را دوباره بررسی می‌کند).
- **now:** API یک publication در وضعیت `pending` می‌سازد، job را enqueue می‌کند و فوراً `202 Accepted` برمی‌گرداند. job درخواست `POST /v1/posts` را با `publishNow: true` می‌فرستد. نتیجهٔ نهایی از طریق `GET /posts/{id}` و webhook خروجی به tenant می‌رسد.
- **پست منتشرشدهٔ اینستاگرام** نه ویرایش می‌شود و نه حذف. upstream حذف پست `published` را رد می‌کند و endpoint unpublish هم اینستاگرام را پشتیبانی نمی‌کند. نتیجه: `409 POST_STATE_CONFLICT` با پیام روشن. ماتریس قابلیت این را با `can_delete_published=false` و `can_edit_published=false` اعلام می‌کند.

### 11.2 Idempotency (لایهٔ ما + سه لایهٔ upstream)

> **`Idempotency-Key` در برابر `X-Request-Id` در API ما:** idempotency فقط با header `Idempotency-Key` انجام می‌شود. `X-Request-Id` فقط شناسهٔ ردگیری لاگ است (§12.1) و **هیچ اثر dedupe ندارد**. چون درخواست اولیه به `x-request-id` اشاره کرده بود و مشتریان B2B ممکن است آن را با idempotency اشتباه بگیرند، این تفاوت در OpenAPI (هر دو زبان) و `API.md` با یک مثال صریح توضیح داده می‌شود.

1. **لایهٔ ما:** header `Idempotency-Key` روی `POST /posts`. رکوردی در `idempotency_records` با کلید `(tenant_id, key, route)` و هش بدنه نگه داشته می‌شود. همان کلید با همان بدنه پاسخ اصلی را تکرار می‌کند. همان کلید با بدنهٔ متفاوت `422 IDEMPOTENCY_KEY_REUSED` برمی‌گرداند. اگر اجرای قبلی هنوز در جریان باشد `409 IDEMPOTENCY_IN_PROGRESS` برمی‌گردد. اگر `external_ref` تکراری باشد، `409 DUPLICATE_EXTERNAL_REF` همراه با `details.post_id` برمی‌گردد.
2. **`Idempotency-Key` upstream** (لایهٔ اصلی، پنجرهٔ ۲۴ ساعته، اولین لایه‌ای که upstream بررسی می‌کند): هر publication یک `upstream_idempotency_key` (UUIDv4) دارد که هنگام ساخت publication ساخته و ذخیره می‌شود و در **همهٔ** تلاش‌های همان publication فرستاده می‌شود. upstream تطبیق را فقط روی کلید انجام می‌دهد (نه بدنه)، پیش‌نویس و پستی که با 5xx یا timeout ذخیره شده را هم پوشش می‌دهد و پاسخ 200 با پست اصلی برمی‌گرداند. `POST /posts/{id}/retry` اگر publication را از نو بسازد، کلید تازه می‌گیرد. کلید هرگز بین دو publication مشترک نیست (upstream در آن صورت پست قبلی را برمی‌گرداند و پست جدید ساخته نمی‌شود).
3. **`x-request-id` upstream** (پنجرهٔ ۲۴ ساعته، فقط همراه با همان محتوا): برای هر publication یک مقدار ثابت فرستاده می‌شود. وقتی `Idempotency-Key` هم هست، upstream آن را برای تطبیق نادیده می‌گیرد، پس فقط برای ردگیری و سازگاری است.
4. **dedup محتوایی upstream** (پنجرهٔ ۲۴ ساعته): پاسخ 409 با `existingPostId`:
   - اگر `existingPostId` همان `upstream_post_id` این publication باشد، یا پست upstream با `GET /v1/posts/{existingPostId}` دارای `metadata.publication_id` همین publication باشد، یعنی تلاش قبلی در واقع موفق بوده است. publication **موفق** حساب می‌شود و وضعیتش از همان پست خوانده می‌شود. (این حالت معمولاً با لایهٔ ۲ پیش نمی‌آید، ولی برای پست‌های قدیمی‌تر از پنجرهٔ کلید یا خطای ذخیرهٔ کلید لازم است.)
   - در غیر این صورت `DUPLICATE_CONTENT`. اگر `existingPostId` به پست دیگری از خودمان نگاشت شود، `details.existing_post_id` (UUID ما) هم برگردانده می‌شود.

### 11.3 پیش‌شرط‌ها قبل از ارسال

1. اعتبارسنجی §10.
2. کنترل قابلیت FB (§15).
3. **quota:** `GET /v1/accounts/{id}/instagram/publishing-limit` (با cache سی‌ثانیه‌ای برای هر اکانت). اگر `quotaUsage >= quotaTotal` باشد، پاسخ `429 PUBLISHING_QUOTA_EXHAUSTED` با `details.used`، `details.limit` و `details.window_seconds` است. همیشه مقدار `quotaTotal` زنده ملاک است و عدد ۱۰۰ یا ۵۰ hardcode نمی‌شود.
4. **وضعیت اکانت:** `connected` باشد. در غیر این صورت `409 ACCOUNT_NEEDS_RECONNECT`.

### 11.4 پردازش پاسخ انتشار

| پاسخ upstream | اقدام |
|---|---|
| 201 با `post.status=published` | publication به `published` می‌رود و `platform_post_url` ذخیره می‌شود. |
| 201 با `post.status=scheduled` | `scheduled` |
| 200 با `post` یا `existingPost` (تطبیق idempotency) | مثل حالت 201 روی همان پست |
| 202 با `postId` (پست اصلی هنوز در حال ذخیره است) | `upstream_post_id` ذخیره می‌شود و publication در `publishing` می‌ماند. نتیجه از webhook یا reconcile می‌آید. |
| **207** یا `post.status=failed` یا `platforms[].status=failed` | publication به `failed` می‌رود. `errorMessage` در `error_detail_internal` ذخیره و با §12.4 طبقه‌بندی می‌شود. **همیشه** وضعیت پست و هر platform بررسی می‌شود، نه فقط کد HTTP. |
| `platformSpecificData.droppedCollaborators` غیرخالی | انتشار موفق است، ولی warning `COLLABORATORS_DROPPED` با `details.usernames` در `publications[].warnings` و رویداد `publication.published` قرار می‌گیرد (حذف بی‌صدا ممنوع است). |
| 409 `idempotency_conflict` | تلاش قبلی هنوز در حال پردازش است. publication در `publishing` می‌ماند و job پس از `Retry-After` با همان کلید تکرار می‌شود. |
| 409 (dedup محتوایی) | طبق §11.2 گام ۴: یا موفقیتِ تلاش قبلی، یا `failed` با کد `DUPLICATE_CONTENT` |
| 429 | publication در `pending` می‌ماند و job با `Retry-After` دوباره زمان‌بندی می‌شود. پس از ۳ بار، `failed` با کد `RATE_LIMITED`. |
| 5xx یا timeout | retry با همان `upstream_idempotency_key`. اگر نهایتاً نتیجه نامعلوم ماند، reconcile با `GET /v1/posts?accountId=` و جست‌وجو بر اساس `metadata.publication_id`. |

> در `metadata` پست upstream همیشه `{"publication_id": "<uuid>", "tenant": "<uuid>"}` قرار می‌گیرد تا reconcile و مسیریابی webhook دقیق باشد. این metadata فقط داخلی است و به tenant برنمی‌گردد.

- **کدهای پاسخ `POST /posts` در API ما:**
  | وضعیت | کد |
  |---|---|
  | بدنه از نظر ساختار یا قواعد مشترک همهٔ اکانت‌ها نامعتبر است (مثلاً caption بلند، فیلد ناشناخته، timezone نامعتبر) | `422 VALIDATION_FAILED` و هیچ چیزی ساخته نمی‌شود |
  | همهٔ اکانت‌ها پذیرفته شدند | `202` (`now`) یا `201` (`draft`، `at`، `queue`) |
  | بعضی اکانت‌ها همان لحظه رد شدند (قاعدهٔ وابسته به اکانت: login method، `ACCOUNT_NEEDS_RECONNECT`، quota، gate قابلیت FB) و بقیه پذیرفته شدند | **`207`** با `results[]` برای هر اکانت: `{account_id, status: accepted\|rejected, publication_id?, error: {error_code, message, details}?}` |
  | همهٔ اکانت‌ها به دلیل وابسته به اکانت رد شدند | کد خطای مشترک اگر همه یکی باشند، وگرنه `207` با همه `rejected` |
- **207 یک پاسخ موفق چندوضعیتی است**، نه envelope خطا. پس در کاتالوگ خطا نیست. مشتری باید همیشه `results[].status` را بررسی کند، نه فقط کد HTTP (همان توصیهٔ upstream). شکست‌هایی که بعداً حین انتشار upstream رخ می‌دهند (207 upstream) هم‌زمان برنمی‌گردند و از طریق `GET /posts/{id}` (`publications[].status`) و رویداد `publication.failed` اطلاع داده می‌شوند.
- **reconcile پست‌های گیرکرده:** job دوره‌ای publicationهایی را که بیش از ۱۰ دقیقه در `publishing` مانده‌اند یا بیش از ۱۵ دقیقه از `scheduled_for` گذشته و هنوز `scheduled` هستند، با `GET /v1/posts/{id}` بررسی می‌کند.
- **retry:** `POST /posts/{id}/retry` برای اینستاگرام `POST /v1/posts/{upstreamId}/retry` را صدا می‌زند و برای native، job را دوباره enqueue می‌کند.

### 11.5 پلتفرم‌های native (تلگرام، بله، ایتا)

- در v2 همان entityهای `social_posts` و `social_publications` استفاده می‌شوند و driverهای موجود (`infrastructure/platforms/*`) **بدون تغییر رفتار** از طریق `NativeAdapter` portهای `PublishingPort` را پیاده می‌کنند. driverها بین v1 و v2 مشترک‌اند. پس هر تغییری در آن‌ها باید تست‌های v1 را هم سبز نگه دارد.
- قابلیت‌ها (دکمه، ویرایش، حذف) از ماتریس می‌آیند. فیلد `instagram` برای این پلتفرم‌ها رد می‌شود و برای هر پلتفرم یک بلوک اختیاری هم‌نام (مثل `telegram`) وجود دارد.
- endpointهای v1 (`/api/v1/posts`، `/api/v1/connections` و `/api/v1/webhooks/*`) **حذف نمی‌شوند** و قراردادشان تغییر نمی‌کند (§4.6). Postman و `API.md` فعلی v1 دست نمی‌خورند و مستندات v2 جدا ساخته می‌شوند (§17).

---

## 12. مدل خطا و نگاشت خطاهای upstream

### 12.1 Envelope (برای همهٔ خطاها بدون استثنا)

```json
{
  "error_code": "FEATURE_REQUIRES_FACEBOOK_LOGIN",
  "message": "This feature requires an account connected with Facebook Login.",
  "details": {"feature": "catalog_audio", "account_id": "8c1f…"},
  "request_id": "req_01J…"
}
```

- **دامنه:** این envelope فقط برای مسیرهای `/api/v2/*` است. handlerها بر اساس پیشوند مسیر عمل می‌کنند و پاسخ‌های `/api/v1/*` همان قالب فعلی `{"detail": ...}` را حفظ می‌کنند (R16). تست `test_v1_frozen` این را بررسی می‌کند.
- handler سراسری برای این‌ها ثبت می‌شود: `SocialHubError`، `RequestValidationError` (تبدیل به `VALIDATION_FAILED` با `details.fields`)، `StarletteHTTPException` (404 و 405 هم در همین قالب)، و `Exception` (تبدیل به `INTERNAL_ERROR` و لاگ کامل).
- `request_id` در header `X-Request-Id` هم برمی‌گردد. اگر tenant آن را فرستاده باشد، همان استفاده می‌شود.
- **زبان:** `Accept-Language` با q-value parse می‌شود. زبان‌های پشتیبانی‌شده `fa` و `en` هستند و پیش‌فرض `en` است. header `Content-Language` هم تنظیم می‌شود. لاگ‌ها همیشه انگلیسی‌اند.
- `message` هرگز متن upstream یا Meta را مستقیم نمی‌آورد. فقط کدهای عددی Meta مجازند: `details.platform_code` و `details.platform_subcode`.

### 12.2 کاتالوگ کدها

| error_code | HTTP | en | fa |
|---|---|---|---|
| `UNAUTHORIZED` | 401 | Missing or invalid API key. | کلید API ارسال نشده یا نامعتبر است. |
| `FORBIDDEN` | 403 | You do not have access to this resource. | به این منبع دسترسی ندارید. |
| `ROUTE_NOT_FOUND` | 404 | Endpoint not found. | مسیر درخواستی وجود ندارد. |
| `METHOD_NOT_ALLOWED` | 405 | Method not allowed. | این متد برای این مسیر مجاز نیست. |
| `VALIDATION_FAILED` | 422 | The request is invalid. See details.fields. | درخواست نامعتبر است؛ جزئیات را در details.fields ببینید. |
| `IDEMPOTENCY_KEY_REUSED` | 422 | This Idempotency-Key was used with a different request. | این Idempotency-Key قبلاً با درخواست دیگری استفاده شده است. |
| `IDEMPOTENCY_IN_PROGRESS` | 409 | A request with this Idempotency-Key is still in progress. | درخواستی با این Idempotency-Key هنوز در حال پردازش است. |
| `RATE_LIMITED` | 429 | Too many requests. Retry after the indicated delay. | تعداد درخواست‌ها زیاد است؛ پس از زمان اعلام‌شده دوباره تلاش کنید. |
| `SERVICE_UNAVAILABLE` | 503 | The service is temporarily unavailable. Please retry. | سرویس موقتاً در دسترس نیست؛ دوباره تلاش کنید. |
| `OUTCOME_UNKNOWN` | 502 | The outcome is unknown. Check the result before retrying. | نتیجهٔ عملیات نامشخص است؛ پیش از تلاش دوباره نتیجه را بررسی کنید. |
| `PLATFORM_ERROR` | 502 | The social platform rejected or failed the request. | شبکهٔ اجتماعی درخواست را رد کرد یا انجام نداد. |
| `INTERNAL_ERROR` | 500 | Internal error. | خطای داخلی رخ داد. |
| `PLATFORM_NOT_SUPPORTED` | 400 | This platform is not supported. | این پلتفرم پشتیبانی نمی‌شود. |
| `PLATFORM_DISABLED_FOR_TENANT` | 403 | This platform is not enabled for your account. | این پلتفرم برای حساب شما فعال نیست. |
| `CAPABILITY_NOT_SUPPORTED` | 400 | This operation is not supported on this platform. | این عملیات در این پلتفرم پشتیبانی نمی‌شود. |
| `FEATURE_REQUIRES_FACEBOOK_LOGIN` | 400 | This feature requires an account connected with Facebook Login. | این قابلیت نیازمند اتصال با Facebook Login است. |
| `FEATURE_DISABLED_FOR_TENANT` | 400 | This feature is disabled for your account. | این قابلیت برای حساب شما غیرفعال است. |
| `FEATURE_LOCKED` | 403 | This feature is locked by the service operator and cannot be enabled. | این قابلیت توسط اپراتور سرویس قفل شده و قابل فعال‌سازی نیست. |
| `FEATURE_NOT_AVAILABLE` | 403 | This feature is not available for this account yet. | این قابلیت هنوز برای این اکانت در دسترس نیست. |
| `ACCOUNT_NOT_FOUND` | 404 | Account not found. | اکانت پیدا نشد. |
| `ACCOUNT_NEEDS_RECONNECT` | 409 | The account must be reconnected. | اکانت باید دوباره متصل شود. |
| `ACCOUNT_DISCONNECTED` | 409 | The account is disconnected. | اتصال اکانت قطع شده است. |
| `ACCOUNT_PERMISSION_MISSING` | 403 | The account did not grant the permission required for this operation. | اکانت مجوز لازم برای این عملیات را نداده است. |
| `ACCOUNT_LIMIT_REACHED` | 403 | The maximum number of connected accounts has been reached. | سقف تعداد اکانت‌های متصل پر شده است. |
| `CONNECT_SESSION_NOT_FOUND` | 404 | Connect session not found. | جلسهٔ اتصال پیدا نشد. |
| `CONNECT_SESSION_EXPIRED` | 410 | The connect session has expired. Start again. | جلسهٔ اتصال منقضی شده است؛ دوباره شروع کنید. |
| `CONNECT_SESSION_INVALID` | 409 | The connect session is not in a valid state for this action. | جلسهٔ اتصال در وضعیت مناسب برای این کار نیست. |
| `RETURN_URL_NOT_ALLOWED` | 400 | return_url is not in your allowlist. | return_url در فهرست مجاز شما نیست. |
| `CONNECT_CANCELLED` | 400 | The user cancelled or declined the authorization. | کاربر مجوز را لغو یا رد کرد. |
| `CONNECT_PERSONAL_ACCOUNT_NOT_SUPPORTED` | 400 | Only Instagram Business or Creator accounts can be connected. | فقط اکانت‌های Business یا Creator اینستاگرام قابل اتصال‌اند. |
| `CONNECT_ACCOUNT_MISMATCH` | 409 | The authorized account is not the expected one. | اکانتی که مجوز داد با اکانت مورد انتظار یکی نیست. |
| `CONNECT_LOGIN_METHOD_MISMATCH` | 409 | To change the login method, disconnect the account and connect it again. | برای تغییر روش ورود، اکانت را قطع و دوباره متصل کنید. |
| `CONNECT_NO_ELIGIBLE_PAGE` | 400 | No Facebook Page with a linked Instagram professional account was found. | هیچ Page فیسبوکی با اکانت حرفه‌ای اینستاگرام متصل پیدا نشد. |
| `CONNECT_PAGE_NOT_FOUND` | 404 | The selected page is no longer available. | Page انتخاب‌شده دیگر در دسترس نیست. |
| `CONNECT_FAILED` | 502 | The connection could not be completed. | اتصال کامل نشد. |
| `POST_NOT_FOUND` | 404 | Post not found. | پست پیدا نشد. |
| `POST_STATE_CONFLICT` | 409 | This action is not allowed in the post's current state. | این کار در وضعیت فعلی پست مجاز نیست. |
| `DUPLICATE_CONTENT` | 409 | Identical content was published to this account in the last 24 hours. | محتوای مشابه در ۲۴ ساعت گذشته روی این اکانت منتشر شده است. |
| `DUPLICATE_EXTERNAL_REF` | 409 | A post with this external_ref already exists. | پستی با این external_ref از قبل وجود دارد. |
| `PUBLISHING_QUOTA_EXHAUSTED` | 429 | The account's 24-hour publishing quota is exhausted. | سهمیهٔ انتشار ۲۴ ساعتهٔ اکانت تمام شده است. |
| `INSUFFICIENT_AUDIENCE` | 422 | This data is only available for accounts with at least 100 followers. | این داده فقط برای اکانت‌هایی با حداقل ۱۰۰ دنبال‌کننده در دسترس است. |
| `MEDIA_NOT_FOUND` | 404 | Media not found. | مدیا پیدا نشد. |
| `MEDIA_NOT_READY` | 409 | The media upload is not complete. | آپلود مدیا کامل نشده است. |
| `UPLOAD_TOKEN_INVALID` | 403 | The upload link is invalid or expired. | لینک آپلود نامعتبر یا منقضی است. |
| `UPLOAD_TOO_LARGE` | 413 | The file is too large. | حجم فایل بیش از حد مجاز است. |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | This file type is not supported. | این نوع فایل پشتیبانی نمی‌شود. |
| `CONVERSATION_NOT_FOUND` / `MESSAGE_NOT_FOUND` / `COMMENT_NOT_FOUND` / `STORY_NOT_FOUND` / `AUDIO_NOT_FOUND` / `AUTOMATION_NOT_FOUND` / `CONTACT_NOT_FOUND` | 404 | … not found. | … پیدا نشد. |
| `MESSAGING_WINDOW_CLOSED` | 403 | The messaging window is closed for this contact. | پنجرهٔ پیام‌رسانی با این مخاطب بسته است. |
| `THREAD_OWNED_BY_OTHER_APP` | 409 | Another app currently controls this conversation. | اپ دیگری در حال حاضر کنترل این گفتگو را دارد. |
| `ATTACHMENT_FETCH_FAILED` | 422 | The attachment URL could not be downloaded. | فایل پیوست از URL داده‌شده دریافت نشد. |
| `PRIVATE_REPLY_ALREADY_SENT` | 409 | A private reply was already sent for this comment. | برای این کامنت قبلاً پاسخ خصوصی ارسال شده است. |
| `PRIVATE_REPLY_WINDOW_EXPIRED` | 409 | Private replies are only allowed within 7 days of the comment. | پاسخ خصوصی فقط تا ۷ روز پس از کامنت مجاز است. |
| `AUTOMATION_CONFLICT` | 409 | An active automation already exists for this post. | برای این پست از قبل یک automation فعال وجود دارد. |

کدهای warning سطح publication (در `publications[].warnings`): `COLLABORATORS_DROPPED`.

کدهای سطح publication (در `publications[].error_code` و رویداد `publication.failed`): `MEDIA_FETCH_FAILED`، `MEDIA_PROCESSING_FAILED`، `PLATFORM_DAILY_LIMIT_REACHED`، `PLATFORM_BLOCKED_REQUEST`، `TOKEN_EXPIRED`، `LOCATION_INVALID`، `SPONSOR_NOT_FOUND`، `AUDIO_UNAVAILABLE`، `DUPLICATE_CONTENT`، `ACCOUNT_DISCONNECTED`، `RATE_LIMITED` و `PUBLISH_FAILED` (پیش‌فرض).

### 12.3 نگاشت خطاهای HTTP upstream

| upstream (status / `code`) | ما | ملاحظات |
|---|---|---|
| 400 `instagram_audio_requires_facebook_login`، `instagram_paid_partnership_requires_facebook_login`، `instagram_likes_require_facebook_login` | `FEATURE_REQUIRES_FACEBOOK_LOGIN` | این حالت باید با gate محلی (§15) پیشگیری شود. رسیدن به این ردیف یعنی باگ، پس هشدار هم داده می‌شود. |
| 400 `invalid_field_value` (با `param`) | `VALIDATION_FAILED` | `param` به نام فیلد خودمان نگاشت می‌شود. اگر نگاشتی وجود نداشت، فیلد `request` استفاده می‌شود. |
| 400 دیگر | `VALIDATION_FAILED` یا `PLATFORM_ERROR` | اگر `type=platform_error` بود، `PLATFORM_ERROR` |
| 401 `missing_credentials` / `invalid_credentials` | `SERVICE_UNAVAILABLE` | **کلید ما مشکل دارد.** هشدار P1 داده می‌شود و به tenant چیزی دربارهٔ کلید گفته نمی‌شود. |
| 402 (`payment_required`، `insufficient_balance` و مشابه) | `SERVICE_UNAVAILABLE` | هشدار billing |
| 403 دسترسی به profile | `SERVICE_UNAVAILABLE` | هشدار binding یا ایزوله‌سازی |
| 403 «Inbox addon required» / 402 analytics | `FEATURE_NOT_AVAILABLE` | هشدار پلن |
| 403 `PLATFORM_BETA_RESTRICTED` | `FEATURE_NOT_AVAILABLE` | |
| 403 `reconnect_required` | `ACCOUNT_NEEDS_RECONNECT` | وضعیت اکانت هم به‌روز می‌شود. |
| 403 `message_allowance_exceeded` | `SERVICE_UNAVAILABLE` | هشدار billing |
| 404 | `<RESOURCE>_NOT_FOUND` | منبع از روی endpoint تعیین می‌شود. |
| 409 dedup روی posts (دارای `existingPostId`) | `DUPLICATE_CONTENT` یا موفقیت | طبق §11.2 گام ۴. ابتدا بررسی می‌شود که پست موجود متعلق به همین publication نباشد. |
| 409 `idempotency_conflict` | داخل job: صبر و retry. در فراخوانی هم‌زمان: `IDEMPOTENCY_IN_PROGRESS` | `Retry-After` منتقل می‌شود. |
| 409 `account_mismatch` | `CONNECT_ACCOUNT_MISMATCH` | |
| 409 automation فعال روی همان پست | `AUTOMATION_CONFLICT` | |
| 409 «another app owns the thread» | `THREAD_OWNED_BY_OTHER_APP` | |
| 422 استفادهٔ مجدد از Idempotency-Key | `IDEMPOTENCY_KEY_REUSED` | |
| 422 `attachment_fetch_failed` | `ATTACHMENT_FETCH_FAILED` | |
| 429 | `RATE_LIMITED` | `Retry-After` منتقل می‌شود. |
| 500 یا 502 با `type=platform_error` | `PLATFORM_ERROR` | `details.platform_code` و `platform_subcode` (فقط عدد) |
| 503 `temporarily_unavailable` | `SERVICE_UNAVAILABLE` | `Retry-After` |
| timeout یا خطای شبکه | GET: `SERVICE_UNAVAILABLE`. نوشتن غیر-idempotent: `OUTCOME_UNKNOWN` | |

**موارد ویژهٔ private reply:** پاسخ 400 با `details.privateReplyConsumed=true` به `PRIVATE_REPLY_ALREADY_SENT` نگاشت می‌شود. Meta subcode `2534024` به `PRIVATE_REPLY_WINDOW_EXPIRED`. پاسخ 429 با `privateReplyOutcome=not_sent` به `RATE_LIMITED` (و retry ایمن است). پاسخ 502 با `privateReplyOutcome=unknown` به `OUTCOME_UNKNOWN` (و retry ممنوع است).

### 12.4 طبقه‌بندی `errorMessage` در شکست انتشار (heuristic)

| الگو (case-insensitive) | کد publication |
|---|---|
| `cannot process video from this url`، `google drive`، `dropbox`، `onedrive`، `media fetch failed` | `MEDIA_FETCH_FAILED` |
| `maximum of \d+ posts per day` | `PLATFORM_DAILY_LIMIT_REACHED` |
| `instagram blocked your request` | `PLATFORM_BLOCKED_REQUEST` |
| `duplicate content` | `DUPLICATE_CONTENT` |
| `access token expired` | `TOKEN_EXPIRED` (اکانت هم `needs_reconnect` می‌شود) |
| `rejected locationid` | `LOCATION_INVALID` |
| `sponsor` به‌همراه `resolve`/`not found` | `SPONSOR_NOT_FOUND` |
| `audio` به‌همراه `unavailable` | `AUDIO_UNAVAILABLE` |
| `mute`، `codec`، `aspect ratio`، `duration` | `MEDIA_PROCESSING_FAILED` |
| سایر موارد | `PUBLISH_FAILED` |

- این جدول در `mappers.py` به‌صورت داده‌محور (data-driven) پیاده می‌شود. برای هر ردیف یک fixture تست وجود دارد که از پیام‌های واقعی گرفته شده است.
- متن خام فقط در `error_detail_internal` ذخیره و در API ادمین (پنل) نمایش داده می‌شود، **بعد از scrub برند**.

---

## 13. Webhookها

### 13.1 ثبت subscription (برای هر workspace، با master key)

```http
POST /v1/webhooks/settings
{
  "name": "codenegar-social-<workspace_id>",
  "url": "https://api.<our-domain>/api/v2/social/ingress/upstream/<workspace_id>",
  "secret": "<random 32 bytes, stored encrypted>",
  "events": ["post.published","post.failed","post.partial","post.scheduled","post.cancelled",
             "post.platform.published","post.platform.failed","post.platform.deleted",
             "account.connected","account.disconnected","account.permissions_changed","account.rate_limited",
             "message.received","message.sent","message.edited","message.deleted","message.delivered",
             "message.read","message.failed","reaction.received","comment.received","mention.received",
             "conversation.started"],
  "isActive": true
}
```

- ثبت و به‌روزرسانی را `ProvisioningService` هنگام ساخت workspace انجام می‌دهد. چرخش secret این‌طور است: `PUT /v1/webhooks/settings` با secret جدید، و تا ۱۰ دقیقه هر دو secret پذیرفته می‌شوند.
- upstream یک webhook را اگر ۳ روز موفقیتی نداشته باشد خودکار غیرفعال می‌کند. job روزانه `GET /v1/webhooks/settings` و `GET /v1/webhooks/logs?status=failed` را بررسی و هشدار می‌دهد. اقدام بعدی (redeliver یا test) در پنل انجام می‌شود.

### 13.2 دریافت (ingress)

`POST /api/v2/social/ingress/upstream/{workspace_id}`، عمومی و بدون API key:

1. بدنهٔ خام خوانده می‌شود (حداکثر ۱MB).
2. **امضا اجباری است:** HMAC-SHA256 روی بدنهٔ خام با secret همان workspace، و مقایسه با header امضا به‌صورت constant-time. اگر امضا نامعتبر باشد، پاسخ 401 است و هیچ پردازشی انجام نمی‌شود. اگر secret تنظیم نشده باشد، **برنامه بالا نمی‌آید** (به‌جز `APP_ENV=development`).
   > قالب دقیق مقدار header (hex خام یا پیشوند `sha256=`) باید با `POST /v1/webhooks/test` در staging تأیید و fixtureاش در `tests/fixtures/upstream_webhooks/` ذخیره شود. parser باید هر دو قالب را بپذیرد.
3. dedupe: `X-…-Event-Id` (برابر با `id` در payload) در `webhook_ingress_events.event_id` با `INSERT … ON CONFLICT DO NOTHING` ثبت می‌شود. اگر تکراری بود، 200 برمی‌گردد و کار تمام است.
4. فوراً `200` برمی‌گردد و job `process_ingress_event(event_id)` در صف قرار می‌گیرد. در payload صف فقط شناسه می‌رود.
5. رویدادهای `webhook.test` فقط لاگ می‌شوند.

### 13.3 پردازش

1. شناسهٔ اکانت طبق جدول spec استخراج می‌شود: `account.accountId` برای `account.*`، `message.*`، `reaction.*`، `conversation.*`، `comment.*`، `mention.*` و `post.platform.*`. برای `post.published`، `post.failed`، `post.partial`، `post.scheduled` و `post.cancelled` از `post.platforms[].accountId` (برای هر target) استفاده می‌شود.
2. مسیریابی از طریق L7 (§5.2) انجام می‌شود. رویداد با اکانت ناشناخته وضعیت `quarantined` می‌گیرد و metric و هشدار ثبت می‌شود.
3. **post.\***: با `metadata.publication_id` publication پیدا و وضعیتش به‌روز می‌شود. اگر رویداد برای پستی باشد که از مسیر ما ساخته نشده، `ignored`.
4. **account.\***: وضعیت اکانت به‌روز می‌شود (§8.9).
5. **message.\*، comment.\*، reaction.\***: payload نرمال (§9.5) ساخته می‌شود. URLها به relay و شناسه‌ها به Opaque Ref تبدیل می‌شوند.
6. رویداد نرمال در `tenant_webhook_deliveries` قرار می‌گیرد (§13.4).
7. **رویدادهای lifecycle پیام** (`message.edited`، `message.deleted`، `message.read`، `message.delivered` و `message.failed`) هر کدام نوع رویداد جدای خودشان را دارند و به یک رویداد کلی تبدیل نمی‌شوند. `message.deleted` متن اصلی را فقط در صورتی تحویل می‌دهد که `retain_deleted_messages=true` باشد (پیش‌فرض: false). این مقدار از `PUT /settings/instagram` قابل تنظیم است (§15).
8. **تاریخچهٔ DM هنگام اتصال:** upstream پس از اتصال تاریخچهٔ موجود را در پس‌زمینه بازپخش می‌کند (حداکثر ۵۰۰ گفتگو برای هر اکانت و ۵۰۰ پیام آخر هر گفتگو). این پیام‌ها **webhook تولید نمی‌کنند** و خوانده‌شده وارد می‌شوند. پس ما هم برایشان رویداد خروجی نمی‌سازیم، و مشتری باید تاریخچه را با endpointهای list بخواند. این رفتار در مستندات عمومی توضیح داده می‌شود. اگر پس از اتصال تاریخچه‌ای نیامد ولی پیام‌های جدید می‌رسند، علتش خاموش بودن «Connected tools» در تنظیمات خود اینستاگرام کاربر است. این حالت در `GET /accounts/{id}/health` به‌صورت issue با کد `MESSAGE_HISTORY_ACCESS_DISABLED` و `recommended_action: reconnect` گزارش می‌شود.

### 13.4 Webhook خروجی به tenant

- بدنه: `{"id": "<uuid>", "type": "message.received", "created_at": "…", "account_id": "…", "data": {...}}`.
- headerها: `X-Codenegar-Event`، `X-Codenegar-Event-Id`، `X-Codenegar-Timestamp` و `X-Codenegar-Signature: t=<ts>,v1=<hex hmac_sha256(secret, f"{ts}.{body}")>`.
- retry: backoff نمایی تا ۲۴ ساعت (۸ تلاش). همهٔ تلاش‌ها در `tenant_webhook_deliveries` ثبت می‌شوند و از طریق API (و پنل) قابل مشاهده و redeliver هستند.
- فهرست رویدادها در پیوست B آمده است.

---

## 14. مدیا: آپلود و relay

### 14.1 آپلود از طریق ما (proxy بدون ذخیره)

1. `POST /media` با `{filename, content_type, size_bytes}`. نوع و حجم طبق §10.1 و فهرست `contentType`های مجاز upstream بررسی می‌شود. سپس `POST /v1/media/presign` با `{filename, contentType}` فراخوانی و `uploadUrl`، `publicUrl` و `key` **فقط در دیتابیس** ذخیره می‌شوند.
2. پاسخ: `{"media_id", "upload_url": "https://api.<our-domain>/api/v2/social/media/<id>/content?token=<signed>", "upload_expires_at"}`. **`uploadUrl` upstream هرگز بیرون نمی‌رود.**
3. `PUT /media/{id}/content` با توکن امضاشده: بدنه به‌صورت stream (`httpx` با `content=request.stream()`) به `uploadUrl` upstream فرستاده می‌شود. `Content-Length` اجباری است و با `size_bytes` مقایسه می‌شود. در موفقیت وضعیت `ready` می‌شود.
4. عمر `uploadUrl` upstream یک ساعت است. اگر upload در این مدت شروع نشود، وضعیت `expired`.

### 14.2 URL خارجی

`POST /media` با `{source_url}` یک رکورد `kind=external` می‌سازد. قبل از انتشار، URL به‌صورت اختیاری (و برای ویدیو اجباری) با `POST /v1/tools/validate/media` بررسی می‌شود. حفاظت SSRF هم اعمال می‌شود: فقط `https`، resolve DNS انجام می‌شود، و IPهای خصوصی، loopback و link-local رد می‌شوند.

### 14.3 Relay (نمایش مدیای upstream به tenant)

- هر URL مدیا که از upstream می‌آید (تصویر پروفایل، پیوست پیام، thumbnail، مدیای استوری، `publicUrl` آپلود) در mapper به `RelayUrl` تبدیل می‌شود: `https://api.<our-domain>/api/v2/social/media/r/<token>`.
- `token = base64url(AES-GCM(RELAY_TOKEN_KEY, {"u": url, "t": tenant_id, "e": exp}))`. توکن stateless و opaque است و پیش‌فرض انقضایش ۲۴ ساعت است.
- endpoint عمومی است، چون `<img src>` نمی‌تواند header بفرستد. فرایند: توکن رمزگشایی می‌شود، انقضا بررسی می‌شود، **میزبان URL با allowlist داخلی** (`media_hosts.py` شامل دامنه‌های مدیای upstream و CDNهای Meta) تطبیق داده می‌شود، و سپس پاسخ با `StreamingResponse` stream می‌شود (پشتیبانی از `Range`، عبور `Content-Type` و `Content-Length`، و `Cache-Control: private, max-age=3600`).
- هیچ redirectی به URL upstream انجام نمی‌شود و هیچ header upstreamی (مثل `Server` یا `x-*`) منتقل نمی‌شود.
- URLهای CDN خود Meta (`*.cdninstagram.com` و `*.fbcdn.net`) نام upstream را ندارند، ولی **برای یکدستی** آن‌ها هم relay می‌شوند. استثنا: `catalog_audio.preview_url` که حجیم است و به‌طور مستقیم برگردانده می‌شود.

---

## 15. کنترل قابلیت‌های Facebook Login

| قابلیت (کلید تنظیم) | چه چیزهایی را کنترل می‌کند |
|---|---|
| `ads` | `POST /accounts/{id}/ads-connection` |
| `catalog_audio` | `instagram.catalog_audio` در پست، و endpointهای `/instagram/audio*` |
| `paid_partnership` | `instagram.paid_partnership.*` |
| `comment_likes` | `/comments/{ref}/like` و `comment_actions.like` در automation |

```http
GET /api/v2/social/settings/instagram
→ {"facebook_login_features": {"ads": true, "catalog_audio": true, "paid_partnership": true, "comment_likes": true},
   "locked_features": [],
   "default_timezone": "Asia/Tehran",
   "retain_deleted_messages": false}
PUT /api/v2/social/settings/instagram
{"facebook_login_features": {"ads": false}}
```

- **مدل opt-out:** پیش‌فرض همه `true` است. فقط overrideها ذخیره می‌شوند.
- **دو سطح کنترل:**
  - **tenant** (با `X-API-Key`، از جمله لاراول به‌نام tenant): از طریق `PUT /settings/instagram` قابلیت را خاموش یا روشن می‌کند.
  - **اپراتور** (با توکن ادمین، `PUT /api/v2/admin/tenants/{id}/platforms/instagram`): می‌تواند قابلیتی را در `locked_features` بگذارد، مثلاً وقتی پلن مشتری شامل آن نیست. قابلیت قفل‌شده همیشه غیرفعال است. tenant نمی‌تواند آن را روشن کند: `PUT` با `true` برای آن پاسخ `403 FEATURE_LOCKED` می‌گیرد. `locked_features` در GET فقط‌خواندنی است.
- **ترتیب بررسی** در `FeatureGate.assert_allowed(account, settings, feature)`:
  1. اگر قابلیت در `locked_features` باشد یا tenant آن را غیرفعال کرده باشد: `400 FEATURE_DISABLED_FOR_TENANT` با `details.feature` و `details.locked` (true یا false).
  2. اگر `account.login_method != facebook_login` باشد: `400 FEATURE_REQUIRES_FACEBOOK_LOGIN` با `details.feature` و `details.account_id`. اکانت‌های `instagram_login` **همیشه** رد می‌شوند.
- هیچ فیلدی بی‌صدا حذف یا نادیده گرفته نمی‌شود. اگر فیلد گیت‌شده‌ای در درخواست باشد و مجاز نباشد، کل درخواست رد می‌شود.
- در OpenAPI این فیلدها `x-requires-facebook-login: true` دارند و توضیحشان با «نیازمند اتصال با Facebook Login» (fa) یا «Requires Facebook Login connection» (en) شروع می‌شود.

---

## 16. جلوگیری از نشت برند upstream

### 16.1 allowlist نام

نام upstream (و مشتقاتش، مثل برند قبلی آن یعنی `Late`، که در headerهای `X-Late-*` دیده می‌شود) **فقط** در این مسیرها مجاز است:

```
src/social_hub/infrastructure/upstream/zernio/**
tests/contract/fixtures/**
tests/fixtures/upstream_webhooks/**
tests/unit/upstream/zernio/**
docs/internal/**
```

- env varها نام خنثی دارند: `UPSTREAM_SOCIAL_BASE_URL`، `UPSTREAM_SOCIAL_MASTER_KEY` و `UPSTREAM_SOCIAL_WEBHOOK_SECRET` (پیوست C).
- نام جدول‌ها، ستون‌ها، routeها، لاگ‌ها و metricها همه از `upstream` استفاده می‌کنند.

### 16.2 Guard در CI: `tests/guards/test_no_vendor_leak.py`

1. **اسکن repo:** همهٔ فایل‌های track‌شده بیرون از allowlist با regex `(?i)zernio|getlate|late\.dev|x-late-` بررسی می‌شوند و نباید تطبیقی داشته باشند.
2. **OpenAPI:** هر دو سند en و fa تولید و serialize می‌شوند و نه نام upstream و نه دامنه‌اش در آن‌ها نباید باشد. در کنار آن، هیچ property با نام upstream (`platformSpecificData`، `mediaItems`، `accountId` و غیره) در schemaهای عمومی نباید باشد. این فهرست ممنوع از روی snapshot spec upstream استخراج می‌شود: نام فیلدهای camelCase upstream که در schemaهای ما به همان شکل وجود دارند.
3. **مستندات عمومی:** `docs/API.md` و `docs/postman/*.json` (v1)، و `docs/v2/**`، `docs/postman/v2/**` و `docs/openapi/v2/**`.
4. **کاتالوگ خطا:** همهٔ پیام‌های en و fa.
5. **پاسخ‌های runtime در تست‌ها:** یک fixture در pytest، `TestClient` را wrap می‌کند و **بدنه و headerهای هر پاسخ** در کل suite را با همان regex و فهرست دامنه‌های upstream بررسی می‌کند.

### 16.3 Guard در runtime (دفاع در عمق)

- middlewareای که بدنهٔ پاسخ‌های JSON را (تا ۲۵۶KB) برای دامنه یا نام upstream اسکن می‌کند. در `development` و `test` exception می‌دهد. در `production` لاگ `vendor_leak_detected` و metric ثبت می‌کند و پاسخ را تغییر نمی‌دهد، چون رفع مشکل باید در کد انجام شود.
- `scrub_brand(text)` فقط برای نمایش متن خام خطا **در API ادمین** استفاده می‌شود.
- **URLهای مجوز OAuth:** `authUrl` upstream ممکن است دامنهٔ upstream را در `redirect_uri` یا `state` داشته باشد. برای همین هرگز در بدنهٔ پاسخ نمی‌آید و فقط از `GET /connect/go/{launch_token}` با `302` به آن redirect می‌شود (§8.2). headerهای `Location` این endpoint از اسکن runtime مستثنا هستند. این تنها استثنای مجاز است و در R-1 و R-7 پوشش داده شده.

---

## 17. OpenAPI دوزبانه و مستندات عمومی

- مسیرهای زنده (فقط برای v2): `/api/v2/openapi.json` (en)، `/api/v2/openapi.fa.json`، `/api/v2/docs` و `/api/v2/docs/fa` (Swagger UI با `dir="rtl"` برای fa). عنوان: `Codenegar Social API` و `API شبکه‌های اجتماعی کدنگار`. سند v2 فقط مسیرهای `/api/v2/social/*` را دارد. مسیرهای ادمین در سند جدای داخلی می‌آیند و مسیرهای v1 در سند v2 نیستند.
- `/openapi.json` و `/docs` فعلی برای v1 دست نمی‌خورند، ولی در production فقط از شبکهٔ داخلی در دسترس‌اند، چون محصول B2B فقط v2 است.
- **محدودیت‌ها در مستندات عمومی:** یک بخش «What you cannot do / محدودیت‌ها» در هر دو زبان: stickerهای استوری (نظرسنجی، سؤال، لینک، شمارش معکوس)، جست‌وجوی مکان با نام (به جایش شناسهٔ Page)، پخش زنده، Guides، فیلترها، product tag، انتشار روی اکانت شخصی، حذف یا ویرایش پست منتشرشده، بازپخش تاریخچهٔ DM بدون webhook (§13.3) و تفاوت `Idempotency-Key` با `X-Request-Id` (§11.2).
- **منبع متن‌ها:** `api/openapi/texts.en.yaml` و `texts.fa.yaml` با کلیدهای ساختاری:
  ```yaml
  operations:
    posts.create: {summary: "Create a post", description: "…"}
  schemas:
    CreatePostRequest.caption: {description: "…", example: "…"}
  tags:
    posts: "Posts"
  ```
  builder سند پایه را از FastAPI می‌گیرد و برای هر زبان summary، description و example را از کاتالوگ تزریق می‌کند. **متن مستقیم در decorator یا `Field(description=…)` ممنوع است.** فقط کلید کاتالوگ مجاز است.
- **`tests/docs/test_openapi_fa_complete.py`:** هر operation، tag و property عمومی باید کلید در **هر دو** فایل داشته باشد، و مقدار fa برابر مقدار en نباشد (برای تشخیص کپی). این تست fallback بی‌صدا را می‌گیرد.
- علامت Facebook Login: `x-requires-facebook-login: true` به‌اضافهٔ پیشوند متنی (§15).
- **تولید artifactها:** `scripts/export_openapi.py` خروجی `docs/openapi/v2/openapi.en.json` و `openapi.fa.json` را می‌سازد. `scripts/generate_postman.py` collection جدای v2 را (`docs/postman/v2/`) از OpenAPI انگلیسی تولید می‌کند و Postman و `API.md` فعلی v1 دست نمی‌خورند. مستند عمومی v2 در `docs/v2/API.md` نوشته می‌شود. تولید Postman (بدون نوشتن دستی؛ test scriptهای Postman فقط کد وضعیت و envelope را بررسی می‌کنند). CI بررسی می‌کند که artifactهای commit‌شده با خروجی تازه یکی باشند.
- `docs/v2/API.md` در دو زبان (`API.en.md` و `API.fa.md`) با برند Codenegar نوشته می‌شود و فقط سطح عمومی v2 را توضیح می‌دهد.

---

## 18. امنیت

| موضوع | قاعده |
|---|---|
| احراز هویت tenant | `X-API-Key` (هش SHA-256 در دیتابیس، موجود در master) |
| احراز هویت ادمین | `Authorization: Bearer <admin token>` برای `/api/v2/admin/*`. جزئیات و نقش‌ها در سند پنل §6 آمده است. `/api/v1/tenants` سر جایش می‌ماند ولی محافظت می‌شود (§4.6). |
| رمزنگاری secretها | MultiFernet با `ENCRYPTION_KEYS` (فهرست برای چرخش) برای master key، scoped key، secret webhook و توکن‌های connect |
| کلیدهای جدا | `OPAQUE_REF_KEY` (AES-SIV)، `RELAY_TOKEN_KEY` (AES-GCM) و `UPLOAD_TOKEN_KEY` (HMAC). هیچ کلیدی دو کاربرد ندارد. |
| صف | payload jobها فقط شناسه دارند. تست §20 این را بررسی می‌کند. باگ `process_interaction_job` در master هم در همین فاز اصلاح می‌شود. |
| open redirect | allowlist برای `return_url` |
| CSRF در callback | nonce تصادفی ۳۲ بایتی که هش‌شده ذخیره می‌شود، یک‌بارمصرف است و TTL پانزده‌دقیقه‌ای دارد |
| SSRF | relay فقط به میزبان‌های allowlist وصل می‌شود. URLهای خارجی tenant فقط `https` و غیرخصوصی هستند. |
| Webhook ingress | امضای اجباری، سقف حجم، dedupe و پاسخ سریع |
| محدودیت نرخ API ما | برای هر tenant: ۶۰۰ درخواست در دقیقه (قابل تنظیم) و ۳۰ درخواست در دقیقه برای `POST /posts` |
| لاگ | redaction (§7.1). هیچ token، کلید یا متن پیام کاربر نهایی در سطح INFO لاگ نمی‌شود. |
| حذف داده | حذف tenant (§5.3). `webhook_ingress_events` پس از ۳۰ روز و `idempotency_records` پس از ۲۴ ساعت پاک می‌شوند. |

---

## 19. مشاهده‌پذیری

- **فیلدهای ثابت لاگ:** `request_id`، `tenant_id`، `account_id`، `upstream_endpoint` (نام endpoint در registry، نه مسیر خام)، `upstream_status`، `upstream_request_id` و `duration_ms`.
- **metricها:**
  - `upstream_requests_total{endpoint,status}` و `upstream_latency_seconds{endpoint}`
  - `upstream_ratelimit_remaining{workspace}`
  - `isolation_violation_total` (هشدار روی هر مقدار > 0)
  - `vendor_leak_detected_total` (هشدار روی هر مقدار > 0)
  - `webhook_ingress_total{type,status}` و `webhook_ingress_lag_seconds`
  - `publication_result_total{platform,status,error_code}`
  - `connect_session_result_total{login_method,status,error_code}`
  - `tenant_webhook_delivery_total{status}`
- **هشدارها:**
  - P1: 401 از upstream (کلید ما)، `isolation_violation`، `vendor_leak`، و webhook غیرفعال یا شکست بیش از ۳۰ دقیقه.
  - P2: نرخ شکست انتشار بیش از ۲۰٪ در ۱۵ دقیقه، provisioning در وضعیت `failed`، و رویداد قرنطینه‌شده.

---

## 20. استراتژی تست

| سطح | مسیر | پوشش |
|---|---|---|
| واحد | `tests/unit/` | validatorها، mapperها (با fixtureهای upstream از نمونه‌های spec)، feature gate، opaque ref، relay token و طبقه‌بندی خطا |
| قرارداد | `tests/contract/` | registry در برابر snapshot spec (§7.2) |
| یکپارچه | `tests/integration/` | همهٔ routeها با `TestClient` به‌اضافهٔ upstream جعلی (respx) و Postgres واقعی (testcontainers) |
| ایزوله‌سازی | `tests/isolation/` | §5.5 |
| معماری | `tests/architecture/` | import-linter، نبود پارامتر `dict` یا `Any` در routeها، `Container` از نوع frozen، و نبود `/v1/` بیرون از `endpoints.py` |
| guard | `tests/guards/` | نشت برند، نبود SDK upstream در وابستگی‌ها، و نبود secret در payload jobها |
| مستندات | `tests/docs/` | کامل بودن ترجمهٔ fa و هم‌خوانی artifactها |
| e2e در staging | چک‌لیست دستی + اسکریپت `scripts/e2e_instagram.py` | اتصال با هر دو روش ورود، انتشار فید، carousel، reel و استوری، زمان‌بندی، DM، کامنت، private reply، automation، webhook و screenshotهای white-label |

**قواعد fixture:**
- پاسخ‌های جعلی upstream از مثال‌های خود spec یا از ضبط پاسخ واقعی staging ساخته می‌شوند و سپس **ناشناس‌سازی** می‌شوند. ساختن دستی پاسخ بدون مرجع ممنوع است.
- هر endpoint در پیوست A حداقل یک تست موفق و یک تست خطا دارد.

---

## 21. توسعه‌پذیری: افزودن پلتفرم جدید

### 21.1 ماتریس قابلیت (`application/adapters/capabilities.py`)

```python
@dataclass(frozen=True)
class SocialCapabilities:
    provider: Literal["upstream", "native"]
    connect_mode: Literal["oauth", "credentials"]
    login_methods: tuple[str, ...]
    publish: bool; schedule: bool; drafts: bool
    edit_published: bool; delete_published: bool
    media_types: frozenset[str]; max_media_per_post: int; caption_limit: int
    buttons: bool; inbox: bool; comments: bool; automations: bool; analytics: bool
    facebook_login_features: frozenset[str]
```

| | Instagram | Telegram | Bale | Eitaa |
|---|---|---|---|---|
| provider | upstream | native | native | native |
| connect | oauth | credentials (bot token + chat) | credentials | credentials |
| publish / schedule / drafts | ✓ / ✓ (+ queue) / ✓ | ✓ / ✓ (Arq، جدید در v2) / ✓ | ✓ / ✓ (Arq، جدید در v2) / ✓ | ✓ / ✓ (Arq، جدید در v2) / ✓ |
| edit / delete published | ✗ / ✗ | ✓ / ✓ | طبق driver | طبق driver |
| buttons | ✗ | ✓ | ✓ | طبق driver |
| inbox / comments / automations / analytics | ✓ / ✓ / ✓ / ✓ | ✗ | ✗ | ✗ |

`GET /platforms` همین ماتریس را (فیلترشده برای tenant) برمی‌گرداند و پنل UI را بر اساس آن می‌سازد.

### 21.2 چک‌لیست افزودن یک پلتفرم دیگر از upstream (مثلاً Facebook یا TikTok)

1. endpointهای جدید به `endpoints.py` اضافه می‌شوند و contract test سبز می‌شود.
2. mapperها و DTOهای مخصوص پلتفرم (برای مثال بلوک `facebook` در پست) نوشته می‌شوند.
3. validatorها در `application/validators/<platform>.py` اضافه می‌شوند.
4. capability در ماتریس ثبت می‌شود.
5. connect flow: اگر پلتفرم مرحلهٔ انتخاب دارد، endpoint انتخاب مخصوص آن پلتفرم (مثلاً `/v1/connect/facebook/select-page`) طبق همان الگوی §8.5 پیاده می‌شود.
6. متن‌های OpenAPI در هر دو زبان، تست‌های ایزوله‌سازی (خودکار از OpenAPI) و fixtureهای webhook اضافه می‌شوند.
7. `GET /platforms` و پنل به‌طور خودکار پلتفرم جدید را نشان می‌دهند.

### 21.3 چک‌لیست پلتفرم native جدید

driver با `PlatformDriver` موجود نوشته می‌شود. `NativeAdapter` آن را به portها وصل می‌کند. سپس capability، validator، ingress webhook مخصوص پلتفرم (اگر وجود دارد) زیر `/api/v2/social/ingress/<platform>/{account_id}` با secret مخصوص هر اکانت، و تست‌ها اضافه می‌شوند.

---

## 22. نقشهٔ راه پیاده‌سازی

هر فاز یک یا چند PR مستقل است. یک فاز **فقط** وقتی تمام‌شده محسوب می‌شود که Definition of Done (DoD) آن کامل شده باشد.

| فاز | محتوا | DoD |
|---|---|---|
| **P0 پایه** | snapshot قرارداد v1 (`test_v1_frozen`)، router `/api/v2` کنار v1، envelope خطا برای handlerهای `/api/v2`، i18n، کاتالوگ، `request_id`، routeهای `/api/v2/admin` با توکن، محدودسازی شبکه‌ای `/api/v1/tenants` (§4.6)، اصلاح payload در `process_interaction_job`، `Container` از نوع frozen، و import-linter به‌اضافهٔ guardها (نشت برند، معماری) | همهٔ تست‌های guard و معماری سبز. تست‌های فعلی v1 و `test_v1_frozen` بدون تغییر سبز. هیچ پاسخ خطای v2 خارج از envelope نیست. |
| **P1 مدل داده و provisioning** | migrationهای §6 (به‌اضافهٔ مهاجرت `platform_connections`)، crypto (MultiFernet، AES-SIV، relay)، `upstream_workspaces`، `ProvisioningService`، bootstrap workspace پیش‌فرض از env، ثبت webhook | با ساخت tenant، provisioning خودکار انجام می‌شود (respx). تست idempotency برای profile. |
| **P2 کلاینت upstream** | transport، registry کامل پیوست A، DTOها، نگاشت خطا (§12.3)، retry و rate limit | contract test و تست نگاشت خطا (parametrized) سبز |
| **P3 اتصال** | §8 کامل: sessionها، callback، انتخاب، reconnect، disconnect، health و reconcile | تست‌های integration هر دو روش ورود. **e2e در staging به‌اضافهٔ تصمیم دربارهٔ R-1.** |
| **P4 مدیا** | §14 | تست stream، SSRF و انقضا |
| **P5 انتشار** | §10.1، §11 و §15. اتصال driverهای تلگرام، بله و ایتا به portهای v2 از طریق `NativeAdapter` (بدون تغییر رفتار v1)، scheduling native، و ابزار import اتصال‌های v1 (§4.6). | تست 201، 200 با `existingPost`، 207، 409، 429، زمان‌بندی native، quota و gate |
| **P6 inbox و کامنت** | §9.2 inbox و کامنت، ice breakers و follow-status | تست ایزوله‌سازی خودکار برای همهٔ endpointهای جدید |
| **P7 automation** | §9.4 و §10.3 | |
| **P8 analytics** | insights، followers، demographics، online-followers و analytics پست | |
| **P9 webhook** | ingress (§13.2، §13.3) و outbound (§13.4) | fixtureهای ضبط‌شده از staging |
| **P10 مستندات** | OpenAPI دوزبانه، Postman تولیدی و `API.md` | `test_openapi_fa_complete` و هم‌خوانی artifactها |
| **P11 سخت‌سازی** | metricها، هشدارها، محدودیت نرخ API، تقسیم عادلانهٔ rate limit upstream بین tenantها (§7.5) و jobهای پاک‌سازی | runbook عملیاتی |
| **P12 مهاجرت لاراول** | انتقال پنل social-manager به v2، import اتصال‌های native هر tenant، فعال‌سازی توکن ادمین روی `/api/v1/tenants` (R-12) | لاراول هیچ فراخوانی‌ای به v1 ندارد. پس از آن، زمان sunset v1 تصمیم‌گیری می‌شود. |

### 22.1 چه چیزی از branch `feature/instagram-integration-v1` قابل استفاده است

| قابل استفاده (بعد از بازبینی) | کنار گذاشته شود |
|---|---|
| ساختار کاتالوگ i18n و `resolve_locale` | `infrastructure/providers/zernio/client.py` (مسیرهای اشتباه) |
| منطق `facebook_feature_gate` (کلیدها به §15 تغییر نام پیدا می‌کنند) | `api/v1/social/instagram_extra.py` (passthrough و `dict`) |
| routeهای OpenAPI دوزبانه در `main.py` (بدون `_strip_provider_brand`) | `container._LazyRegistry` |
| `BotPlatformAdapter` به‌عنوان نقطهٔ شروع `NativeAdapter` | `scrub_urls_in_obj` و `keys_to_snake` |
| کد streaming در `media_relay.py` | `api/v1/social/webhooks.py` |
| migration 0002 فقط به‌عنوان الگو (با جدول‌های §6 بازنویسی می‌شود) | تست‌های upstream بدون fixture مرجع |

---

## 23. ریسک‌های باز و سؤال‌های upstream

| شناسه | ریسک یا سؤال | اقدام | مسدودکنندهٔ |
|---|---|---|---|
| R-1 | صفحهٔ exit-notice روی دامنهٔ upstream برای `redirect_url` روی دامنهٔ ما | سؤال از upstream دربارهٔ whitelist یا custom domain. در غیر این صورت، تصمیم مکتوب اپراتور. | go-live اتصال |
| R-2 | آیا کلید `scope=profiles` همهٔ endpointهای مسیر tenant (connect، select-account، inbox، comments، automations، analytics، media/presign، tools/validate) را پشتیبانی می‌کند؟ | تست staging با کلید scoped، و ثبت نتیجه در پیوست A | P3 |
| R-3 | سقف تعداد profile در پلن upstream و هزینهٔ آن (هر tenant یک profile) | بررسی پلن و تنظیم هشدار ظرفیت | P1 |
| R-4 | addonهای Inbox و Analytics (پاسخ‌های 403 و 402) | فعال‌سازی در پلن قبل از P6 و P8 | P6، P8 |
| R-5 | قالب دقیق header امضای webhook | ضبط با `POST /v1/webhooks/test` | P9 |
| R-6 | محدودیت نرخ upstream به ازای کلید است یا workspace؟ (روی تعداد workspaceها اثر دارد) | سؤال از upstream | P11 |
| R-7 | OAuth app اختصاصی برای `instagram_login` نیازمند App Review در Meta است | شروع فرایند App Review به موازات P3 | white-label کامل |
| R-8 | حذف یا ویرایش پست منتشرشدهٔ اینستاگرام ممکن نیست | به مشتری در مستندات اعلام شود | — |
| R-9 | دسترسی ساعت‌ها در `online_followers` با timezone نامعلوم | در مستندات اعلام شود و داده خام برگردانده شود | — |
| R-10 | سقف آیتم carousel: راهنما ۱۰ و schema زندهٔ upstream ۲۰ | تست واقعی در staging با ۱۱ تا ۲۰ آیتم. سپس `INSTAGRAM_MAX_CAROUSEL_ITEMS` تنظیم می‌شود. | P5 |
| R-11 | rate limit upstream بین همهٔ tenantهای یک workspace مشترک است (از جمله ۱۸۰۰ درخواست در ساعت برای کامنت‌ها) | تقسیم عادلانه (§7.5). برای tenantهای پرمصرف، workspace جدا (§5.4). | P6، P11 |
| R-12 | `/api/v1/tenants` بدون احراز هویت است و افزودن توکن، قرارداد لاراول را تغییر می‌دهد | تا هماهنگی، محدودیت IP در reverse proxy. سپس توکن ادمین با تاریخ از پیش اعلام‌شده. | P0، P12 |
| R-13 | یک ربات تلگرام یا بله فقط یک webhook دارد، پس نمی‌تواند هم‌زمان در v1 و v2 فعال باشد | import به‌صورت انتقال انجام می‌شود (اتصال v1 غیرفعال می‌شود) و به tenant اطلاع داده می‌شود (§4.6) | P5 |

---

## پیوست A: نگاشت کامل endpointها

> همهٔ مسیرهای ستون upstream در OpenAPI رسمی بررسی و تأیید شده‌اند (2026-11-13). ستون «کلید» مشخص می‌کند فراخوانی با کلید scoped (S) انجام می‌شود یا با master key (M).

**A. اتصال و اکانت‌ها**

| # | upstream | کلید | مصرف‌کننده |
|---|---|---|---|
| A1 | `GET /v1/connect/{platform}` (`profileId`، `headless`، `loginMethod`، `redirect_url`، `reconnectAccountId`، `expectedUsername`، `scopes`، `oauthAppId`) | S | `POST /connect-sessions` و `POST /accounts/{id}/reconnect` |
| A2 | `GET /v1/connect/instagram/select-account` (`X-Temp-Token`، `X-Connect-Token`) | S | `GET /connect-sessions/{id}` |
| A3 | `POST /v1/connect/instagram/select-account` | S | `POST /connect-sessions/{connect_token}/select` |
| A4 | `GET /v1/connect/{platform}/ads` | S | `POST /accounts/{id}/ads-connection` |
| A5 | `GET /v1/connect/handoffs/{handoffId}` | S | (اختیاری: ادامهٔ اتصال روی موبایل با QR در پنل) |
| A6 | `GET /v1/accounts` (`profileId`، `platform`) | S | callback، reconcile و `GET /accounts` |
| A7 | `PUT /v1/accounts/{accountId}` | S | `PATCH /accounts/{id}` |
| A8 | `DELETE /v1/accounts/{accountId}` | S | `DELETE /accounts/{id}` |
| A9 | `GET /v1/accounts/{accountId}/health`، `GET /v1/accounts/health` | S | health و job روزانه |
| A10 | `GET/POST /v1/accounts/{accountId}/webhook-subscription` | M | API ادمین |
| A11 | `POST/GET/PUT/DELETE /v1/profiles[/{profileId}]` | M | provisioning |
| A12 | `GET/POST /v1/api-keys`، `DELETE /v1/api-keys/{keyId}` | M | provisioning و چرخش کلید |

**B. انتشار، مدیا و analytics**

| # | upstream | کلید | مصرف‌کننده |
|---|---|---|---|
| B1 | `POST /v1/posts` (`Idempotency-Key` و `x-request-id`؛ `queuedFromProfile`/`queueId`؛ `platforms[].customContent`/`customMedia`) | S | job انتشار |
| B2 | `GET /v1/posts` (`profileId`، `accountId`)، `GET /v1/posts/{postId}` | S | reconcile |
| B3 | `PUT /v1/posts/{postId}` | S | `PATCH /posts/{id}` (scheduled) |
| B4 | `DELETE /v1/posts/{postId}` (به‌جز وضعیت published) | S | `DELETE /posts/{id}` |
| B5 | `POST /v1/posts/{postId}/retry` | S | `POST /posts/{id}/retry` |
| B6 | `GET /v1/accounts/{accountId}/instagram/publishing-limit` | S | quota |
| B7 | `POST /v1/media/presign` | S | `POST /media` |
| B8 | `GET /v1/accounts/{accountId}/instagram/audio[/{audioId}]` | S | audio (FB) |
| B9 | `GET /v1/accounts/{accountId}/instagram/stories` | S | stories |
| B10 | `GET /v1/accounts/{accountId}/instagram/stories/{storyId}/insights` | S | story insights |
| B11 | `POST /v1/tools/validate/post` | S | `POST /posts/validate` |
| B12 | `POST /v1/tools/validate/media` | S | `POST /media/validate` و پیش‌شرط انتشار |
| B13 | `GET /v1/analytics` (`accountId`، `profileId`، `postId`) | S | `/analytics/posts*` |
| B14 | `GET /v1/analytics/instagram/account-insights` | S | `/accounts/{id}/analytics/insights` |
| B15 | `GET /v1/analytics/instagram/follower-history` | S | `/accounts/{id}/analytics/followers` |
| B16 | `GET /v1/analytics/instagram/demographics` | S | `/accounts/{id}/analytics/demographics` |
| B17 | `GET /v1/analytics/instagram/online-followers` | S | `/accounts/{id}/analytics/online-followers` |
| B18 | `GET/POST/PUT/DELETE /v1/queue/slots` (`profileId`، `queueId`) | S | `/settings/publishing-queue` |

**C. Inbox، کامنت و automation**

| # | upstream | کلید | مصرف‌کننده |
|---|---|---|---|
| C1 | `GET /v1/inbox/conversations` (`accountId`، `platform`، `status`، `cursor`، `limit`) | S | list گفتگوها |
| C2 | `GET/PUT /v1/inbox/conversations/{conversationId}` (`accountId`) | S | get و archive |
| C3 | `GET /v1/inbox/conversations/{conversationId}/messages` | S | list پیام‌ها |
| C4 | `POST /v1/inbox/conversations/{conversationId}/messages` (`Idempotency-Key`) | S | ارسال پیام |
| C5 | `POST/DELETE /v1/inbox/conversations/{conversationId}/messages/{messageId}/reactions` | S | reaction |
| C6 | `POST /v1/inbox/conversations/{conversationId}/read` | S | read |
| C7 | `GET /v1/accounts/{accountId}/follow-status/{userId}` | S | follow-status |
| C8 | `GET/PUT/DELETE /v1/accounts/{accountId}/instagram-ice-breakers` | S | ice breakers |
| C9 | `GET /v1/inbox/comments` (`accountId`، `platform`) | S | commented-posts |
| C10 | `GET /v1/inbox/comments/{postId}` (`accountId`، `commentId`) | S | کامنت‌ها و replyها |
| C11 | `POST /v1/inbox/comments/{postId}` (`accountId`، `message`، `commentId`؛ `Idempotency-Key`) | S | کامنت جدید و reply |
| C12 | `DELETE /v1/inbox/comments/{postId}?accountId&commentId` | S | حذف کامنت |
| C13 | `POST/DELETE /v1/inbox/comments/{postId}/{commentId}/hide` | S | hide و unhide |
| C14 | `POST /v1/inbox/comments/{postId}/{commentId}/private-reply` | S | private reply |
| C15 | `POST/DELETE /v1/inbox/comments/{postId}/{commentId}/like` | S | like (FB) |
| C16 | `GET/POST /v1/comment-automations` (`profileId`) | S | list و create |
| C17 | `GET/PATCH/DELETE /v1/comment-automations/{automationId}` | S | get، update و delete (**PATCH، نه PUT**) |
| C18 | `GET /v1/comment-automations/{automationId}/logs` | S | logs |

**D. Webhook (master key)**

| # | upstream | مصرف‌کننده |
|---|---|---|
| D1 | `GET/POST/PUT/DELETE /v1/webhooks/settings` | provisioning و پنل |
| D2 | `POST /v1/webhooks/test` | پنل |
| D3 | `GET /v1/webhooks/logs`، `POST /v1/webhooks/logs/redeliver` | پنل و job سلامت |

> مسیرهایی که در v1 استفاده شده بودند و **وجود ندارند** (برای جلوگیری از تکرار):
> - `/v1/connect/pages`
> - `/v1/connect/select-page`
> - `/v1/connect/connect-ads`
> - `/v1/accounts/{id}/instagram/insights`
> - `/v1/story-reply-automations*` (به جایش: `comment-automations` با `trigger=story_reply`)
> - `.../messages/{id}/reaction` (درستش `/reactions` است)
> - `POST /v1/inbox/comments` بدون `postId`
> - `/v1/inbox/comments/{commentId}/replies|hide|private-reply`
> - `PUT /v1/comment-automations/{id}` (درستش `PATCH` است)

## پیوست B: نگاشت رویدادهای webhook

| upstream | رویداد ما (خروجی به tenant) | داده |
|---|---|---|
| `post.platform.published` یا `post.published` (برای هر target) | `publication.published` | `post_id`، `publication_id`، `account_id`، `platform_post_url` |
| `post.platform.failed` یا `post.failed` | `publication.failed` | به‌اضافهٔ `error_code` |
| `post.partial` | `post.partially_published` | خلاصهٔ publicationها |
| `post.cancelled` | `post.cancelled` | |
| `post.platform.deleted` | `publication.deleted_on_platform` | |
| `account.connected` | `account.connected` | `account_id`، `platform`، `username` |
| `account.disconnected` | `account.disconnected` | `reason: intentional\|token_expired\|unknown` |
| `account.permissions_changed` | `account.permissions_changed` | `permissions[]` (با نام‌های خودمان) |
| `account.rate_limited` | `account.rate_limited` | `retry_after_seconds` |
| `message.received`، `message.sent`، `message.edited`، `message.deleted`، `message.delivered`، `message.read` و `message.failed` | همان نام‌ها | `conversation_ref`، `message` (§9.5) |
| `reaction.received` | `message.reaction` | `message_ref`، `emoji`، `action: added\|removed` |
| `comment.received` | `comment.received` | `comment` (§9.5)، `post_ref` |
| `mention.received` | `mention.received` | |
| `conversation.started` | `conversation.started` | |

## پیوست C: پیکربندی

| متغیر | پیش‌فرض | توضیح |
|---|---|---|
| `PUBLIC_BASE_URL` | — | دامنهٔ عمومی ما برای callback، relay و upload |
| `UPSTREAM_SOCIAL_BASE_URL` | — | فقط برای bootstrap workspace پیش‌فرض. در runtime مقدار از دیتابیس خوانده می‌شود. |
| `UPSTREAM_SOCIAL_MASTER_KEY` | — | فقط برای bootstrap. بعد از آن رمزشده در دیتابیس نگه داشته می‌شود. |
| `UPSTREAM_SOCIAL_WEBHOOK_SECRET` | تصادفی | فقط برای bootstrap |
| `ENCRYPTION_KEYS` | — | فهرست کلیدهای Fernet جداشده با کاما (اولی برای رمز کردن استفاده می‌شود) |
| `OPAQUE_REF_KEY` | — | ۶۴ بایت به‌صورت base64 (AES-SIV) |
| `RELAY_TOKEN_KEY` | — | ۳۲ بایت (AES-GCM) |
| `UPLOAD_TOKEN_KEY` | — | ۳۲ بایت (HMAC) |
| `ADMIN_API_TOKENS` | — | هش توکن‌های ادمین (تا وقتی کاربران ادمین در پنل ساخته شوند) |
| `DEFAULT_TIMEZONE` | `Asia/Tehran` | |
| `CONNECT_SESSION_TTL_SECONDS` | `900` | |
| `INSTAGRAM_MAX_CAROUSEL_ITEMS` | `10` | تا تأیید R-10 |
| `UPSTREAM_TENANT_SHARE_PERCENT` | `20` | سهم هر tenant از ظرفیت rate limit هر workspace (§7.5) |
| `RELAY_TOKEN_TTL_SECONDS` | `86400` | |

دستور bootstrap: `python -m social_hub.scripts.bootstrap_upstream` workspace پیش‌فرض را از env می‌سازد یا به‌روز می‌کند و webhook آن را ثبت می‌کند.

## پیوست D: چک‌لیست هر Pull Request

- [ ] هر مسیر upstream جدید در `endpoints.py` تعریف شده و contract test سبز است.
- [ ] هیچ پارامتر route از نوع `dict` یا `Any` نیست. requestها `extra="forbid"` دارند.
- [ ] responseها با presenter ساخته شده‌اند، URLها از نوع `RelayUrl` و شناسه‌های upstream به‌صورت Opaque Ref هستند.
- [ ] متد جدید port، scope را به‌عنوان پارامتر اول می‌گیرد.
- [ ] endpoint جدید به‌طور خودکار وارد تست ایزوله‌سازی شده (و موارد خاص دستی اضافه شده‌اند).
- [ ] هر خطای جدید در کاتالوگ با متن en و fa و نگاشت upstream ثبت شده است.
- [ ] متن‌های OpenAPI در هر دو فایل کاتالوگ اضافه شده‌اند.
- [ ] `test_no_vendor_leak` سبز است.
- [ ] artifactهای `docs/openapi` و Postman دوباره تولید شده‌اند.
- [ ] هیچ secret یا token در لاگ یا payload صف نیست.
- [ ] هیچ فایل زیر `api/v1/` و هیچ جدول v1 تغییر رفتاری نکرده است. `test_v1_frozen` و تست‌های فعلی v1 سبزند.
- [ ] هیچ URL upstream (از جمله `authUrl`) در بدنهٔ پاسخ v2 نیست.
