# مشخصات پنل مدیریت اتصال و Social Applicationها

> **سند داخلی و محرمانه.** این سند برای پیاده‌سازی پنلی شبیه داشبورد سرویس بالادستی (Zernio) نوشته شده است: پنلی برای کنترل اتصال شبکه‌های اجتماعی و مدیریت social applicationها، با برند **Codenegar**. نام upstream فقط در این سند و در سند یکپارچه‌سازی آمده و هرگز نباید در UI مشتری دیده شود (§9.3).

| مشخصه | مقدار |
|---|---|
| نسخه | 1.0 |
| وضعیت | آمادهٔ پیاده‌سازی (وابسته به فازهای P0 تا P3 سند یکپارچه‌سازی) |
| پیش‌نیاز | `docs/internal/INSTAGRAM_UPSTREAM_INTEGRATION_SPEC.md` (در این سند «سند یکپارچه‌سازی» نامیده می‌شود) |
| backend | social-hub (FastAPI): افزودن **Admin API** و **delegation** |
| frontend | اپ Laravel 13 با Blade، Alpine و Tailwind 4 (همان stack پروژهٔ `codnegar`) در نقش BFF |

---

## فهرست

0. [خلاصه](#0-خلاصه)
1. [اهداف و غیراهداف](#1-اهداف-و-غیراهداف)
2. [مفاهیم](#2-مفاهیم)
3. [پرسوناها و نقش‌ها](#3-پرسوناها-و-نقشها)
4. [معماری](#4-معماری)
5. [Admin API در social-hub](#5-admin-api-در-social-hub)
6. [احراز هویت، delegation و ممیزی](#6-احراز-هویت-delegation-و-ممیزی)
7. [کنسول اپراتور: صفحه‌ها](#7-کنسول-اپراتور-صفحهها)
8. [پنل مشتری: صفحه‌ها](#8-پنل-مشتری-صفحهها)
9. [جریان‌های کلیدی](#9-جریانهای-کلیدی)
10. [UX، زبان و طراحی](#10-ux-زبان-و-طراحی)
11. [پیاده‌سازی Laravel](#11-پیادهسازی-laravel)
12. [امنیت](#12-امنیت)
13. [تست](#13-تست)
14. [نقشهٔ راه](#14-نقشهٔ-راه)
15. [سؤال‌های باز](#15-سؤالهای-باز)
- [پیوست A: ماتریس دسترسی](#پیوست-a-ماتریس-دسترسی)
- [پیوست B: نگاشت صفحه به API](#پیوست-b-نگاشت-صفحه-به-api)

---

## 0. خلاصه

پنل دو بخش در یک اپ دارد:

1. **کنسول اپراتور (Operator Console):** برای تیم Codenegar. بخش‌هایش این‌هاست:
   - مدیریت tenantها و provisioning آن‌ها
   - مدیریت **workspaceهای upstream**، یعنی master keyها
   - مدیریت **Social Applicationها**: OAuth appهای اختصاصی ما روی Meta و پلتفرم‌های دیگر، scopeها و پیش‌فرض‌ها، برندینگ صفحهٔ اتصال، و فعال یا غیرفعال کردن پلتفرم‌ها
   - پایش سلامت اکانت‌ها و webhookها، و ابزارهای پشتیبانی
2. **پنل مشتری (Tenant Workspace):** برای ادمین هر مشتری. بخش‌هایش این‌هاست:
   - اتصال اکانت‌ها (اینستاگرام، تلگرام، بله، ایتا) با تجربه‌ای کاملاً برند Codenegar
   - مشاهدهٔ سلامت اکانت‌ها، reconnect و disconnect
   - تنظیمات قابلیت‌ها، API keyها و webhook

پنل **هیچ‌وقت مستقیم با upstream حرف نمی‌زند** و هیچ کلید upstream در اختیار ندارد. همهٔ عملیات از طریق social-hub انجام می‌شود: کنسول اپراتور از Admin API استفاده می‌کند و پنل مشتری از همان API عمومی `/api/v1/social/*` از طریق delegation. این کار سه نتیجه دارد: (۱) ایزوله‌سازی tenantها (سند یکپارچه‌سازی §5) خودکار به پنل هم سرایت می‌کند، (۲) audit متمرکز می‌ماند، (۳) قرارداد عمومی API با استفادهٔ خود ما تست می‌شود (dogfooding).

---

## 1. اهداف و غیراهداف

**اهداف**

- G1: اپراتور بتواند یک مشتری جدید را از صفر تا «آمادهٔ اتصال» بدون ابزار خط فرمان راه بیندازد.
- G2: اپراتور بتواند Social Applicationها را کامل مدیریت کند: افزودن، آزمون، چرخش secret، تعیین پیش‌فرض، و حذف امن.
- G3: مشتری بتواند اکانت‌هایش را با تجربهٔ white-label وصل کند و سلامت آن‌ها را ببیند.
- G4: پشتیبانی بتواند خطای اتصال، انتشار یا webhook را بدون دسترسی به دیتابیس عیب‌یابی کند.
- G5: هر عملیات حساس audit شود.

**غیراهداف (در این نسخه)**

- ویرایشگر پست، تقویم انتشار و UI مربوط به inbox و کامنت. این‌ها فاز اختیاری PN7 هستند. API آن‌ها در سند یکپارچه‌سازی آماده است.
- billing مشتری.
- اپ موبایل.

---

## 2. مفاهیم

| مفهوم | تعریف در پنل | منبع داده |
|---|---|---|
| **Tenant** | مشتری B2B | `tenants` در social-hub |
| **Workspace** | حساب ما نزد upstream با master key. یک workspace پیش‌فرض وجود دارد و برای مشتری‌های بزرگ می‌توان workspace جدا تعریف کرد. | `upstream_workspaces` |
| **Provisioning** | ساخت profile و کلید scoped برای هر tenant در workspace | `tenant_upstream_bindings` |
| **Social Application** | ترکیب دو چیز برای یک پلتفرم: (الف) **OAuth app** اختصاصی ما روی آن پلتفرم (client id و secret، و برای اینستاگرام اپ Meta)، تا صفحهٔ رضایت نام و لوگوی Codenegar را نشان دهد؛ (ب) **پیکربندی پلتفرم**: فعال یا غیرفعال، روش‌های ورود مجاز، scope areaها و قابلیت‌های FB. | OAuth app در upstream (`/v1/connect/oauth-apps`) به‌اضافهٔ جدول‌های `oauth_app_defaults` و `platform_catalog` در social-hub |
| **Connection** | اکانت متصل (`social_accounts`) | social-hub |
| **Connect Session** | یک تلاش اتصال، که برای عیب‌یابی نمایش داده می‌شود | `connect_sessions` |
| **Branding** | برند صفحهٔ welcome upstream. فقط در حالت standard استفاده می‌شود (سند یکپارچه‌سازی §8.11). | `/v1/connect/welcome-screen` |
| **Upstream Webhook** | subscription هر workspace برای دریافت رویدادها | `/v1/webhooks/settings` به‌اضافهٔ `webhook_ingress_events` |
| **Tenant Webhook** | endpoint مشتری برای دریافت رویدادهای ما | `tenant_webhook_endpoints` |

---

## 3. پرسوناها و نقش‌ها

| نقش | محدوده | کار اصلی |
|---|---|---|
| `super_admin` | همه چیز | مدیریت workspace، master key، Social Application و اپراتورها |
| `operator` | همهٔ tenantها | onboarding، provisioning، تنظیم پلتفرم برای tenant، و delegation |
| `support` | همهٔ tenantها، **فقط خواندنی** | عیب‌یابی session، publication و webhook |
| `tenant_owner` | یک tenant | همه چیز در پنل مشتری، شامل API key و webhook |
| `tenant_admin` | یک tenant | اتصال و قطع اکانت و تنظیمات قابلیت |
| `tenant_viewer` | یک tenant | فقط مشاهده |

ماتریس کامل دسترسی در پیوست A آمده است. اجرای آن با Laravel Policies و پکیج `spatie/laravel-permission` است. social-hub هم نقش را دوباره بررسی می‌کند (§6).

---

## 4. معماری

```mermaid
flowchart LR
  subgraph Browser
    OP[Operator UI]
    TU[Tenant UI]
  end
  subgraph Panel[Laravel Panel - BFF]
    AUTH[Auth + 2FA + RBAC]
    CTRL[Controllers / Blade]
    SHC[SocialHub client]
    PDB[(Panel DB: users, roles,<br/>memberships, panel audit)]
  end
  subgraph SH[social-hub]
    ADM[/api/v1/admin/*/]
    SOC[/api/v1/social/* + delegation/]
    CORE[Services + isolation]
  end
  UP[(Upstream API)]
  OP --> AUTH --> CTRL --> SHC
  TU --> AUTH
  SHC -->|service token + actor| ADM
  SHC -->|service token + X-On-Behalf-Of-Tenant| SOC
  ADM --> CORE
  SOC --> CORE
  CORE --> UP
  CTRL --- PDB
```

- **Panel DB** فقط این‌ها را نگه می‌دارد: کاربران، نقش‌ها، عضویت کاربر در tenant (`tenant_id` که UUID متعلق به social-hub است)، تنظیمات UI و audit سمت پنل. **هیچ secret یا دادهٔ تجاری tenant در پنل ذخیره نمی‌شود.**
- **Callback اتصال:** `return_url` در connect session برابر با یک صفحهٔ پنل است (`https://panel.<domain>/connections/return`). دامنهٔ پنل در allowlist سراسری social-hub قرار دارد، نه در allowlist هر tenant.
- **Relay مدیا:** تصویرهای پروفایل و آواتارها مستقیم از relay در social-hub بارگذاری می‌شوند (URLهای `RelayUrl`).

---

## 5. Admin API در social-hub

> همهٔ endpointها زیر `/api/v1/admin` هستند، همان envelope خطا را دارند (سند یکپارچه‌سازی §12.1)، و در OpenAPI جدا (`/openapi.admin.json`) منتشر می‌شوند. این OpenAPI **عمومی نیست** و در `/docs` مشتری نمایش داده نمی‌شود.

### 5.1 Tenantها

| Method | Path | بدنه و پاسخ |
|---|---|---|
| GET | `/tenants` | `?q=&status=active\|suspended&workspace_id=&cursor=&limit=` و `{items:[TenantSummary], next_cursor}` |
| POST | `/tenants` | `{name, workspace_id?, default_timezone?: "Asia/Tehran", locale?: "fa"}` و پاسخ `201 {tenant, provisioning: {status: "pending"}}`. provisioning خودکار enqueue می‌شود. |
| GET | `/tenants/{id}` | `TenantDetail`: binding، شمار اکانت‌ها و پلتفرم‌های فعال |
| PATCH | `/tenants/{id}` | `{name?, locale?, default_timezone?}` |
| POST | `/tenants/{id}/suspend` و `/resume` | تعلیق، که همهٔ API keyها را موقتاً بی‌اثر و binding را `suspended` می‌کند |
| DELETE | `/tenants/{id}` | `?confirm=<tenant name>`. ترتیب حذف در سند یکپارچه‌سازی §5.3 آمده است. پاسخ `202` (job). |
| GET | `/tenants/{id}/api-keys` | `[{id, name, prefix, last4, created_at, last_used_at, revoked_at}]` |
| POST | `/tenants/{id}/api-keys` | `{name}` و پاسخ `{id, api_key}` (**فقط یک بار**) |
| DELETE | `/tenants/{id}/api-keys/{key_id}` | ابطال |

> **تغییر مدل داده:** ستون `tenants.api_key_hash` در master به جدول `tenant_api_keys(id, tenant_id, name, key_hash, prefix, last4, created_at, last_used_at, revoked_at)` منتقل می‌شود تا چند کلید و چرخش بدون قطعی ممکن باشد. احراز هویت `X-API-Key` روی این جدول انجام می‌شود (به‌روزرسانی `last_used_at` حداکثر یک بار در دقیقه).

### 5.2 Provisioning و پلتفرم‌های هر tenant

| Method | Path | توضیح |
|---|---|---|
| GET | `/tenants/{id}/provisioning` | `{status, workspace_id, profile_ready, key_ready, last_error_code, provisioned_at, key_rotated_at}`. شناسه‌های upstream فقط با نقش `super_admin` برمی‌گردند. |
| POST | `/tenants/{id}/provisioning/retry` | |
| POST | `/tenants/{id}/provisioning/rotate-key` | چرخش کلید scoped (سند یکپارچه‌سازی §5.2، لایهٔ L3) |
| POST | `/tenants/{id}/provisioning/move` | `{workspace_id, confirm}`. wizard انتقال (§9.5). پاسخ `202`. |
| GET | `/tenants/{id}/platforms` | برای هر پلتفرم: `{platform, enabled, allowed_login_methods, facebook_login_features, default_timezone, oauth_app_override_id, allow_standard_mode}` |
| PUT | `/tenants/{id}/platforms/{platform}` | همان فیلدها |
| GET/PUT | `/tenants/{id}/connect-settings` | `{return_url_allowlist: [..]}` (برای مشتری‌هایی که اتصال را در اپ خودشان پیاده کرده‌اند) |
| GET/PUT | `/tenants/{id}/webhook-endpoint` | مشاهده و تنظیم endpoint مشتری توسط پشتیبانی |
| GET | `/tenants/{id}/webhook-endpoint/deliveries` | |
| POST | `/tenants/{id}/webhook-endpoint/deliveries/{delivery_id}/redeliver` | |

### 5.3 Workspaceها

| Method | Path | توضیح |
|---|---|---|
| GET | `/workspaces` | `[{id, name, base_url, is_default, status, master_key_last4, tenants_count, webhook_status}]` |
| POST | `/workspaces` | `{name, base_url, master_key}`. **کلید write-only است.** اول با §5.3.1 آزموده و بعد ذخیره می‌شود، و webhook ثبت می‌شود. |
| GET | `/workspaces/{id}` | جزئیات، شامل `usage` آخرین snapshot |
| PATCH | `/workspaces/{id}` | `{name?, base_url?, master_key?, is_default?, status?}`. تغییر `master_key` همان آزمون را دارد. |
| POST | `/workspaces/{id}/test` | §5.3.1 |
| GET | `/workspaces/{id}/usage` | نگاشت `GET /v1/usage-stats`: `{plan_name, billing_period, has_access, limits, usage}`. **نام پلن و جزئیات billing upstream فقط برای `super_admin`.** |
| DELETE | `/workspaces/{id}` | فقط وقتی tenantی به آن وصل نباشد |

#### 5.3.1 آزمون workspace

1. `GET /v1/usage-stats` با master key. پاسخ 200 و `hasAccess=true` لازم است.
2. `GET /v1/profiles?limit=1` برای اطمینان از دسترسی کامل کلید (کلید محدود به profile رد می‌شود).
3. `GET /v1/connect/oauth-apps?limit=1`. پاسخ 403 یعنی کلید دسترسی مالک ندارد. این حالت هشدار است، نه خطا، ولی بخش Social Applications غیرفعال می‌شود.
4. خروجی: `{ok, checks:[{name, status: pass|warn|fail, code}]}`

### 5.4 Social Applicationها (OAuth appها)

> upstream این appها را در سطح workspace نگه می‌دارد، و فقط مالک یا عضو با دسترسی کامل (با کلید full-scope) می‌تواند آن‌ها را مدیریت کند. پس همهٔ این endpointها با master key همان workspace کار می‌کنند و دسترسی‌شان مخصوص `super_admin` است.

| Method | Path | upstream | توضیح |
|---|---|---|---|
| GET | `/workspaces/{id}/social-apps` | `GET /v1/connect/oauth-apps` (صفحه‌بندی cursor) | `{apps:[SocialApp], platforms:[PlatformSetup]}`. فیلد `platforms` نشان می‌دهد کدام پلتفرم‌ها app اختصاصی می‌پذیرند و هر کدام چه تنظیماتی لازم دارد. |
| POST | `/workspaces/{id}/social-apps` | `POST /v1/connect/oauth-apps` | `{platform, label, client_id, client_secret, meta_app_id?, meta_app_secret?, scope_areas?[]}` و پاسخ `201 {app, redirect_uri}` |
| GET | `/workspaces/{id}/social-apps/{app_id}` | `GET /v1/connect/oauth-apps/{appId}` | |
| PATCH | `/workspaces/{id}/social-apps/{app_id}` | `PATCH /v1/connect/oauth-apps/{appId}` | `{label?, client_secret?, meta_app_id?, meta_app_secret?, scope_areas?}`. **client_id قابل تغییر نیست.** |
| POST | `/workspaces/{id}/social-apps/{app_id}/test` | `POST /v1/connect/oauth-apps/{appId}/test` | پاسخ `{status: valid\|unchecked\|invalid, last_error}` |
| DELETE | `/workspaces/{id}/social-apps/{app_id}` | `DELETE /v1/connect/oauth-apps/{appId}?confirm=` | بدون `confirm=true`، اگر اکانتی روی app باشد، پاسخ `409 SOCIAL_APP_IN_USE` با `details.account_count` است. با `confirm`، همهٔ آن اکانت‌ها به `needs_reconnect` می‌روند. |
| PUT | `/workspaces/{id}/social-apps/defaults` | (فقط در DB ما) | `{"instagram:instagram_login": "<app_id>", "facebook": "<app_id>", ...}` |

**SocialApp (پاسخ):**

```json
{
  "id": "app_…",
  "platform": "instagram",
  "label": "Codenegar Instagram",
  "client_id_masked": "1234…7890",
  "has_client_secret": true,
  "has_meta_app_secret": true,
  "scope_areas": ["posting", "analytics", "comments", "messaging"],
  "status": "valid",
  "last_error": null,
  "redirect_uri": "https://…/callback",
  "accounts_count": 42,
  "is_default_for": ["instagram:instagram_login"],
  "created_at": "…"
}
```

**قواعد:**

- `client_secret` و `meta_app_secret` **write-only** هستند و هرگز برنمی‌گردند. upstream هم آن‌ها را برنمی‌گرداند.
- `redirect_uri` باید در تنظیمات اپ روی پلتفرم (مثلاً Meta App Dashboard، بخش Valid OAuth Redirect URIs) ثبت شود. پنل آن را با دکمهٔ کپی و یک چک‌لیست نشان می‌دهد. `redirect_uri` روی دامنهٔ upstream است، و این ریسک R-7 در سند یکپارچه‌سازی را تشدید نمی‌کند، چون کاربر نهایی آن را نمی‌بیند.
- **انتخاب app هنگام اتصال:** هنگام ساخت connect session، social-hub ابتدا `oauth_app_override_id` مربوط به tenant و پلتفرم را بررسی می‌کند و بعد پیش‌فرض workspace برای `platform:login_method` را. اگر appی پیدا شد، آن را به‌صورت `oauthAppId` می‌فرستد. با `facebook_login` اینستاگرام **هیچ appی فرستاده نمی‌شود**، چون upstream آن را رد می‌کند (سند یکپارچه‌سازی §8.1).
- **scope areas:** پنل فقط areaهایی را نشان می‌دهد که `platforms[].scopeAreas` در upstream مجاز می‌داند. کم کردن area روی اکانت‌های فعلی اثر ندارد تا وقتی reconnect شوند، و پنل این را در یک هشدار توضیح می‌دهد.

### 5.5 برندینگ صفحهٔ اتصال

| Method | Path | upstream |
|---|---|---|
| GET | `/workspaces/{id}/branding` | `GET /v1/connect/welcome-screen` |
| PUT | `/workspaces/{id}/branding` | `PUT /v1/connect/welcome-screen` و `{show_by_default, brand_name, logo_url, primary_color, theme:{heading, trust_line, consent_line, …}}` |

- این برندینگ فقط برای حالت standard (و phone handoff) اثر دارد. با حالت headless، که پیش‌فرض ماست، ترکیب نمی‌شود. پنل همین را در یک توضیح کنار فرم نشان می‌دهد.
- `PUT` در upstream **کل تنظیمات را جایگزین می‌کند**: هر فیلدی که فرستاده نشود پاک می‌شود. پس backend همیشه همهٔ فیلدها را می‌فرستد و فرم پنل همیشه مقدار فعلی را preload می‌کند.
- `logo_url` باید https و مربعی باشد. پنل یک فایل آپلودشده را روی CDN خودمان ذخیره و URL آن را ارسال می‌کند.

### 5.6 Webhook upstream

| Method | Path | توضیح |
|---|---|---|
| GET | `/workspaces/{id}/webhook` | `{registered, is_active, events, url, last_success_at, failures_24h, auto_disabled}`. داده از ترکیب `GET /v1/webhooks/settings` و `webhook_ingress_events` می‌آید. |
| POST | `/workspaces/{id}/webhook/sync` | ثبت یا به‌روزرسانی subscription با فهرست رویدادهای استاندارد (سند یکپارچه‌سازی §13.1) و فعال‌سازی دوباره در صورت auto-disable |
| POST | `/workspaces/{id}/webhook/test` | `POST /v1/webhooks/test` با `{event?}` |
| POST | `/workspaces/{id}/webhook/rotate-secret` | چرخش با پنجرهٔ دو-secret |
| GET | `/workspaces/{id}/webhook/deliveries` | `GET /v1/webhooks/logs` (`status`، `event`، `limit`، `skip`)، نگاشت‌شده به نام‌های خودمان |
| POST | `/workspaces/{id}/webhook/deliveries/redeliver` | `{event_id}` و `POST /v1/webhooks/logs/redeliver` |
| GET | `/webhook-events` | رویدادهای ورودی ما: `?status=quarantined\|failed&type=&workspace_id=` |
| POST | `/webhook-events/{event_id}/reprocess` | پردازش دوباره، مثلاً بعد از اصلاح نگاشت اکانت |
| POST | `/webhook-events/{event_id}/ignore` | |

### 5.7 اکانت‌ها، sessionها و publicationها (پشتیبانی)

| Method | Path | توضیح |
|---|---|---|
| GET | `/accounts` | فیلترهای `tenant_id`، `platform`، `status`، `health=healthy\|warning\|error` و `login_method` |
| GET | `/accounts/{id}` | جزئیات به‌اضافهٔ health زنده، `scope_areas`، روش ورود، آخرین sync، social app استفاده‌شده و ۱۰ شکست اخیر انتشار |
| POST | `/accounts/{id}/resync` | reconcile فوری |
| POST | `/accounts/{id}/repair-webhook` | `POST /v1/accounts/{id}/webhook-subscription`. پنل هشدار می‌دهد که رویدادهای همان چند ثانیه ممکن است از دست بروند. |
| POST | `/accounts/{id}/disconnect` | قطع اجباری با `{reason}` |
| GET | `/connect-sessions` | فیلترهای `tenant_id`، `status`، `error_code`، `login_method`، `from` و `to` |
| GET | `/connect-sessions/{id}` | timeline: ساخت، redirect، callback (پارامترها بعد از حذف tokenها)، انتخاب و نتیجه |
| GET | `/publications` | فیلترهای `status=failed` و `error_code` و غیره |
| GET | `/publications/{id}` | شامل `error_detail_internal` **بعد از scrub برند** |

### 5.8 داشبورد، کاتالوگ پلتفرم و audit

| Method | Path | توضیح |
|---|---|---|
| GET | `/dashboard` | `{tenants:{active,suspended}, accounts:{connected,needs_reconnect,disconnected}, connect_24h:{started,completed,failed,top_errors[]}, publish_24h:{published,failed,top_errors[]}, webhooks:{lag_p95_s, quarantined, auto_disabled_workspaces}, guards:{isolation_violations, vendor_leaks}}` |
| GET | `/platforms` | کاتالوگ سراسری: `[{platform, provider, globally_enabled, capabilities}]` |
| PUT | `/platforms/{platform}` | `{globally_enabled}`. **kill switch:** پلتفرم غیرفعال برای همهٔ tenantها `403 PLATFORM_DISABLED_FOR_TENANT` برمی‌گرداند. |
| GET | `/audit-log` | فیلترهای `actor`، `tenant_id`، `action`، `from` و `to` |

---

## 6. احراز هویت، delegation و ممیزی

### 6.1 توکن سرویس پنل

- پنل با `Authorization: Bearer <panel service token>` به social-hub وصل می‌شود. این توکن به‌صورت هش در `admin_service_tokens(id, name, token_hash, scopes[], created_at, revoked_at)` ذخیره می‌شود.
- scopeهای توکن: `admin:read`، `admin:write`، `admin:super` و `delegate`.
- **هویت انسانی:** هر درخواست headerهای `X-Actor-Id` (شناسهٔ کاربر پنل)، `X-Actor-Role` و `X-Actor-Ip` را دارد. برای جلوگیری از جعل، پنل این سه را با یک HMAC جداگانه (`X-Actor-Signature`) امضا می‌کند و social-hub امضا را بررسی می‌کند.
- social-hub نقش را **دوباره** بررسی می‌کند: برای مثال `PATCH /workspaces` فقط با `X-Actor-Role=super_admin` و توکنی با scope `admin:super` پذیرفته می‌شود. این دفاع در عمق است تا یک باگ در Policyهای پنل به افزایش دسترسی منجر نشود.

### 6.2 Delegation (پنل مشتری)

- درخواست‌های پنل مشتری به **همان** `/api/v1/social/*` عمومی می‌روند، با این headerها:
  - `Authorization: Bearer <panel service token>` (با scope `delegate`)
  - `X-On-Behalf-Of-Tenant: <tenant_id>`
  - `X-Actor-*` به‌اضافهٔ امضا
- `get_tenant_context` در social-hub اول `X-API-Key` را بررسی می‌کند. اگر نبود و توکن سرویس معتبر با scope `delegate` بود، tenant را از header می‌خواند. همهٔ لایه‌های ایزوله‌سازی بعدی دقیقاً مثل یک tenant عادی اعمال می‌شوند.
- **پنل** پیش از فرستادن درخواست بررسی می‌کند که کاربر عضو آن tenant باشد (`tenant_memberships`). اپراتورها برای delegation باید صریحاً حالت «ورود به‌جای مشتری» (impersonation) را فعال کنند. در این حالت یک بنر قرمز ثابت در UI نمایش داده می‌شود و رویداد در audit ثبت می‌شود.
- سقف نرخ درخواست delegation برای هر tenant همان سقف خود tenant است، تا پنل نتواند سهمیهٔ مشتری را بی‌صدا مصرف کند.

### 6.3 Audit

- social-hub در `audit_log` این عملیات را ثبت می‌کند: ساخت، ویرایش و حذف tenant، API key، workspace، social app و branding؛ provisioning؛ تغییر تنظیمات پلتفرم؛ disconnect اجباری؛ repair؛ redeliver؛ و هر درخواست نوشتنی delegation. هر رکورد این فیلدها را دارد: `actor_type=panel_user`، `actor_id`، `actor_role`، `ip` و `tenant_id`.
- پنل هم audit سمت خودش را دارد: ورود، خروج، 2FA، تغییر نقش و شروع یا پایان impersonation.
- هیچ secretی در `metadata` audit ذخیره نمی‌شود. برای secretها فقط `"changed": true` ثبت می‌شود.

---

## 7. کنسول اپراتور: صفحه‌ها

> مسیر پایه `/ops`. منوی کناری راست‌به‌چپ است. برای اشاره به upstream در UI اپراتور فقط عبارت خنثی «سرویس بالادستی» استفاده می‌شود (§12).

### 7.1 داشبورد `/ops`

- کارت‌ها: tenantهای فعال، اکانت‌های متصل و نیازمند reconnect، نرخ موفقیت اتصال و انتشار در ۲۴ ساعت، تأخیر webhook، رویدادهای قرنطینه‌شده، و guardها (باید صفر باشند؛ هر عدد غیرصفر قرمز نمایش داده می‌شود).
- جدول «پرتکرارترین خطاها» برای اتصال و انتشار، با لینک به فهرست فیلترشده.
- منبع: `GET /admin/dashboard`.

### 7.2 Tenantها `/ops/tenants`

- **فهرست:** جست‌وجو و فیلتر وضعیت و workspace. ستون‌ها: نام، وضعیت، provisioning (badge)، تعداد اکانت‌ها، پلتفرم‌های فعال و تاریخ ساخت.
- **ساخت** (modal): نام، workspace (پیش‌فرض)، timezone و زبان. پس از ساخت، صفحهٔ جزئیات باز می‌شود و یک dialog کلید API اولیه را **یک بار** با دکمهٔ کپی نشان می‌دهد.
- **جزئیات** `/ops/tenants/{id}`، با تب‌های زیر:

| تب | محتوا |
|---|---|
| نمای کلی | مشخصات، وضعیت، دکمه‌های تعلیق، ازسرگیری و حذف (حذف با تایپ نام tenant تأیید می‌شود) |
| Provisioning | وضعیت هر گام (profile، کلید)، خطای آخر، و دکمه‌های retry، rotate-key و انتقال workspace |
| پلتفرم‌ها و قابلیت‌ها | برای هر پلتفرم: فعال یا غیرفعال، روش‌های ورود مجاز، override برای social app، `allow_standard_mode`، و چهار سوئیچ قابلیت FB با برچسب «نیازمند اتصال با Facebook Login» |
| اتصال‌ها | اکانت‌های tenant با health و دکمه‌های resync، repair-webhook و disconnect |
| Connect sessions | فهرست و timeline |
| انتشارهای ناموفق | فهرست با `error_code` و جزئیات scrub‌شده |
| API keyها | فهرست، ساخت (نمایش یک‌باره) و ابطال |
| Webhook مشتری | endpoint، رویدادها، تحویل‌ها و redeliver |
| Audit | رویدادهای همین tenant |
| ورود به‌جای مشتری | باز کردن پنل مشتری در حالت impersonation (§6.2) |

### 7.3 Workspaceها `/ops/workspaces` (فقط `super_admin`)

- **فهرست:** نام، پیش‌فرض بودن، وضعیت، `****last4`، تعداد tenantها و وضعیت webhook.
- **ساخت و ویرایش:** نام، base URL و master key (فیلد password، write-only). قبل از ذخیره «آزمون» اجرا می‌شود (§5.3.1) و چک‌لیست pass/warn/fail نمایش داده می‌شود.
- **جزئیات**، با تب‌های زیر:
  - **نمای کلی و مصرف:** snapshot مصرف.
  - **Social Applications:** §7.4.
  - **برندینگ اتصال:** §7.5.
  - **Webhook:** وضعیت، sync، test با انتخاب نوع رویداد، چرخش secret، و جدول تحویل‌ها با فیلتر و دکمهٔ redeliver.
  - **Tenantها:** فهرست tenantهای متصل به این workspace.

### 7.4 Social Applications `/ops/social-apps`

نمای سراسری (برای همهٔ workspaceها) و تب داخل workspace.

**جدول:** پلتفرم (آیکون)، برچسب، `client_id` ماسک‌شده، وضعیت (معتبر، بررسی‌نشده یا نامعتبر به‌همراه آخرین خطا)، scope areas، «پیش‌فرض برای»، تعداد اکانت‌های متصل، و عملیات (آزمون، ویرایش، چرخش secret، پیش‌فرض کردن، حذف).

**wizard افزودن (۵ گام):**

1. **انتخاب پلتفرم:** فقط پلتفرم‌های موجود در `platforms` نمایش داده می‌شوند. متن راهنمای راه‌اندازی هر پلتفرم از همان metadata می‌آید و پیش از نمایش برندزدایی می‌شود.
2. **اطلاعات app:** `label`، `client_id` و `client_secret`. برای اینستاگرام علاوه بر این `meta_app_id` و `meta_app_secret` (اختیاری ولی برای ثبت webhook اپ اختصاصی لازم) و `scope_areas`.
3. **ثبت redirect URI:** نمایش `redirect_uri` با دکمهٔ کپی و چک‌لیست تنظیمات روی پلتفرم (برای Meta: Valid OAuth Redirect URIs، مجوزهای `instagram_business_*`، وضعیت App Review).
4. **آزمون:** `POST …/test`. وضعیت `unchecked` هشدار زرد است و `invalid` خطای قرمز همراه با `last_error`.
5. **پیش‌فرض کردن** (اختیاری): انتخاب `platform:login_method`. برای اینستاگرام فقط `instagram_login` قابل انتخاب است، با توضیح دربارهٔ محدودیت `facebook_login`.

**حذف:** اگر `accounts_count > 0` باشد، یک dialog خطر نمایش داده می‌شود: «N اکانت نیازمند اتصال مجدد می‌شوند». تأیید با تایپ برچسب انجام می‌شود و `confirm=true` ارسال می‌شود. سپس یک گزارش از tenantهای تحت‌تأثیر برای اطلاع‌رسانی نمایش داده می‌شود. upstream برای هر اکانت یک رویداد `account.disconnected` می‌فرستد. پردازشگر webhook ما این رویدادها را به `needs_reconnect` نگاشت می‌کند، نه `disconnected`، چون اکانت با app دیگری قابل اتصال دوباره است (سند یکپارچه‌سازی، پیوست B).

**چرخش secret:** فرم یک‌فیلدی. طبق spec، secret جدید روی همهٔ اکانت‌ها فوراً اعمال می‌شود و توکن‌های فعلی معتبر می‌مانند.

### 7.5 برندینگ اتصال `/ops/workspaces/{id}/branding`

- فرم: `show_by_default`، نام برند (پیش‌فرض «Codenegar»)، لوگو (آپلود)، رنگ اصلی و متن‌های theme.
- پیش‌نمایش زنده‌ای که با HTML و CSS خودمان شبیه‌سازی شده است.
- بنر توضیحی: «فقط در حالت standard استفاده می‌شود. حالت پیش‌فرض (headless) صفحهٔ اتصال را در پنل Codenegar نشان می‌دهد.»

### 7.6 پشتیبانی

- `/ops/accounts`: اکانت‌ها برای همهٔ tenantها، با فیلتر health.
- `/ops/connect-sessions`: با فیلتر `error_code`. timeline هر session یک «راهنمای اقدام» دارد که به هر `error_code` نگاشت شده است. برای مثال `CONNECT_PERSONAL_ACCOUNT_NOT_SUPPORTED` همراه با لینک راهنمای تبدیل به Business.
- `/ops/publications`: انتشارهای ناموفق.
- `/ops/webhook-events`: رویدادهای قرنطینه‌شده یا ناموفق با دکمه‌های reprocess و ignore.
- `/ops/platforms`: kill switch برای هر پلتفرم.
- `/ops/audit`: ممیزی.
- `/ops/users`: کاربران پنل، نقش‌ها، عضویت‌ها و reset کردن 2FA.

---

## 8. پنل مشتری: صفحه‌ها

> مسیر پایه `/app`. تمام متن‌ها برند Codenegar دارند. هیچ عبارتی دربارهٔ upstream، حتی به‌صورت «سرویس بالادستی»، در این بخش نمی‌آید.

### 8.1 اتصال‌ها `/app/connections`

- **شبکهٔ کارت پلتفرم‌ها:** داده از `GET /platforms` (delegation) می‌آید. هر کارت این‌ها را دارد: آیکون، نام، قابلیت‌ها (انتشار، inbox، analytics، به‌شکل badge) و دکمهٔ «اتصال». پلتفرم غیرفعال برای tenant نمایش داده نمی‌شود.
- **فهرست اکانت‌های متصل:** آواتار (relay)، نام کاربری، پلتفرم، روش ورود (badge «Instagram Login» یا «Facebook Login»)، و badge سلامت (سالم، هشدار یا خطا) همراه با tooltip مشکل. عملیات: «جزئیات»، «اتصال مجدد» و «قطع اتصال» (تأیید با نام کاربری).
- **جزئیات اکانت:**
  - health زنده با فهرست مشکل‌ها و `recommended_action`، و یک دکمهٔ اقدام (مثلاً «اتصال مجدد با همهٔ مجوزها»).
  - مجوزهای داده‌شده (`scope_areas`).
  - قابلیت‌های FB: برای اکانت `instagram_login` هر چهار قابلیت غیرفعال نمایش داده می‌شوند، با توضیح «نیازمند اتصال با Facebook Login» و دکمهٔ «اتصال مجدد با Facebook Login» (که قبلش یک dialog توضیح می‌دهد باید اول اکانت قطع شود).
  - quota انتشار (`GET /accounts/{id}/publishing-quota`) به‌صورت نوار پیشرفت.

### 8.2 جریان اتصال اینستاگرام (headless)

1. **modal شروع:**
   - گزینهٔ پیش‌فرض «ورود با اینستاگرام» با توضیح «سریع؛ برای انتشار، پیام و آمار کافی است».
   - بخش جمع‌شده «پیشرفته»: «ورود با فیسبوک»، فقط اگر برای tenant مجاز باشد، با توضیح «لازم برای تبلیغات، موسیقی کاتالوگ و برچسب همکاری تجاری» و پیش‌شرط «اکانت اینستاگرام Business یا Creator متصل به یک Page فیسبوک».
   - چک‌باکس‌های مجوز (پیش‌فرض: همه).
   - نکتهٔ «فقط اکانت‌های Business و Creator».
2. **شروع:** پنل `POST /connect-sessions` را با `return_url=https://panel…/app/connections/return` صدا می‌زند و کاربر را به `authorize_url` می‌فرستد. پنل `session_id` را در session کاربر نگه می‌دارد تا بازگشت بدون پارامتر دستکاری‌شده هم کار کند.
3. **بازگشت** `/app/connections/return?status=&session_id=`:
   - همیشه `GET /connect-sessions/{id}` خوانده می‌شود. به `status` موجود در query اعتماد نمی‌شود.
   - `completed`: صفحهٔ موفقیت با کارت اکانت جدید. اگر `warnings` (مثلاً مجوز ناقص) وجود داشته باشد، یک بنر زرد با دکمهٔ «اتصال مجدد» نمایش داده می‌شود.
   - `awaiting_selection`: **انتخابگر Page**، یک شبکهٔ کارت (نام Page، `@username` اینستاگرام و تصویر) با امکان انتخاب چندتایی. پیام حالت خالی: «هیچ Page فیسبوکی با اکانت حرفه‌ای اینستاگرام پیدا نشد» به‌اضافهٔ راهنما. با دکمهٔ «اتصال»، `POST /selection` ارسال می‌شود. در پاسخ، `failed_options` به‌صورت فهرست جدا نمایش داده می‌شود.
   - `failed`: صفحهٔ خطا با `message` از API (به زبان کاربر) و اقدام پیشنهادی بر اساس `error_code` (جدول §10.4).
   - `expired`: «زمان اتصال تمام شد» به‌اضافهٔ «شروع دوباره».
4. **شمارش معکوس:** در صفحهٔ انتخاب، زمان باقی‌مانده تا `expires_at` نمایش داده می‌شود.

### 8.3 اتصال پلتفرم‌های native (تلگرام، بله و ایتا)

- فرم اطلاعات: توکن ربات و شناسهٔ کانال یا گروه. فیلد توکن write-only است و پس از ذخیره فقط `****last4` نشان داده می‌شود.
- دکمهٔ «آزمون اتصال» (ارسال پیام آزمایشی یا `getMe`، از طریق endpoint آزمون در social-hub).
- راهنمای قدم‌به‌قدم ساخت ربات و ادمین کردن آن در کانال.

### 8.4 تنظیمات `/app/settings`

- **اینستاگرام:** چهار سوئیچ قابلیت FB (مدل opt-out) و timezone پیش‌فرض (`Asia/Tehran`). اگر اپراتور قابلیتی را برای tenant قفل کرده باشد، سوئیچ غیرفعال است و توضیح دارد.
- **API keyها** (فقط `tenant_owner`): ساخت با نام و نمایش یک‌باره، فهرست با `last_used_at`، و ابطال.
- **Webhook:**
  - URL و انتخاب رویدادها (فهرست §B سند یکپارچه‌سازی).
  - secret که یک بار نمایش داده می‌شود، با دکمهٔ «چرخش».
  - دکمهٔ «ارسال آزمایشی».
  - جدول تحویل‌ها (وضعیت، کد پاسخ، تعداد تلاش) با redeliver.
  - نمونه‌کد بررسی امضا در PHP، Python و JS.
- **Return URLهای مجاز:** برای مشتری‌هایی که اتصال را در اپ خودشان پیاده کرده‌اند.

### 8.5 راهنمای توسعه‌دهنده `/app/developers`

- لینک به `/docs` و `/docs/fa` (OpenAPI عمومی).
- کلید API فعال (ماسک‌شده) و نمونهٔ `curl` برای ساخت connect session.

---

## 9. جریان‌های کلیدی

### 9.1 Onboarding مشتری

```mermaid
sequenceDiagram
  participant O as Operator (Panel)
  participant SH as social-hub Admin API
  participant UP as Upstream
  O->>SH: POST /admin/tenants {name}
  SH-->>O: 201 {tenant, provisioning: pending}
  SH->>UP: POST /v1/profiles (Idempotency-Key)
  SH->>UP: POST /v1/api-keys (scope=profiles)
  O->>SH: GET /admin/tenants/{id}/provisioning (polling every 3s, max 60s)
  SH-->>O: ready
  O->>SH: POST /admin/tenants/{id}/api-keys
  SH-->>O: {api_key} (shown once)
  O->>SH: PUT /admin/tenants/{id}/platforms/instagram {enabled, allowed_login_methods}
  O->>O: invite tenant_owner (panel user + membership)
```

### 9.2 افزودن Social Application و پیش‌فرض کردن آن

```mermaid
sequenceDiagram
  participant SA as Super admin
  participant SH as social-hub
  participant UP as Upstream
  SA->>SH: GET /admin/workspaces/{w}/social-apps
  SH->>UP: GET /v1/connect/oauth-apps
  SH-->>SA: apps + platforms (setup hints)
  SA->>SH: POST social-apps {platform: instagram, client_id, client_secret, meta_app_id, meta_app_secret}
  SH->>UP: POST /v1/connect/oauth-apps
  UP-->>SH: {app, redirectUri, status}
  SH-->>SA: {app, redirect_uri}
  SA->>SA: add redirect_uri in Meta App Dashboard
  SA->>SH: POST social-apps/{id}/test
  SA->>SH: PUT social-apps/defaults {"instagram:instagram_login": id}
  Note over SH: new connect sessions for instagram_login send oauthAppId=id
```

### 9.3 اتصال توسط مشتری از طریق پنل

همان §8.2 است. همهٔ فراخوانی‌ها با delegation انجام می‌شوند و callback upstream به social-hub می‌رسد، نه به پنل. پنل فقط `return_url` را دریافت می‌کند.

### 9.4 چرخش master key یک workspace

1. `super_admin` در upstream یک کلید جدید می‌سازد (خارج از پنل، یا از طریق `POST /v1/api-keys` با کلید فعلی در فاز بعد).
2. `PATCH /admin/workspaces/{id} {master_key}`: آزمون اجرا و کلید ذخیره می‌شود.
3. کلیدهای scoped tenantها **تغییر نمی‌کنند**، چون مستقل هستند.
4. کلید قدیمی در upstream ابطال می‌شود.
5. همهٔ این مراحل audit می‌شوند.

### 9.5 انتقال tenant به workspace دیگر

1. wizard اثر کار را نشان می‌دهد: «N اکانت باید توسط مشتری دوباره متصل شوند».
2. `POST /admin/tenants/{id}/provisioning/move {workspace_id}`: binding جدید (`pending`) ساخته می‌شود، profile و کلید در workspace جدید ایجاد می‌شوند، و اکانت‌های فعلی `needs_reconnect` می‌شوند.
3. رویداد `account.needs_reconnect` به webhook مشتری ارسال و در پنل مشتری یک بنر نمایش داده می‌شود.
4. پس از reconnect همهٔ اکانت‌ها (یا با تأیید اپراتور)، deprovision در workspace قدیمی انجام می‌شود: disconnect، حذف profile و حذف کلید.

### 9.6 بازیابی webhook غیرفعال‌شده

1. هشدار به‌صورت badge قرمز در داشبورد نمایش داده می‌شود.
2. در `/ops/workspaces/{id}` تب Webhook، `sync` (که `isActive=true` می‌کند) و سپس `test` اجرا می‌شود.
3. در جدول تحویل‌ها با فیلتر `failed`، redeliver انتخابی (یا گروهی برای ۳۰ روز اخیر، با محدودیت نرخ) انجام می‌شود.
4. در `/ops/webhook-events`، رویدادهای قرنطینه‌شده بررسی می‌شوند.

---

## 10. UX، زبان و طراحی

### 10.1 زبان و جهت

- پیش‌فرض فارسی با `dir="rtl"`. انگلیسی با `dir="ltr"` و انتخابگر زبان در header.
- زبان انتخاب‌شده در `Accept-Language` به social-hub فرستاده می‌شود تا `message` خطاها به همان زبان برگردد.
- در Tailwind 4 از کلاس‌های logical (`ms-*`، `me-*`، `ps-*` و `start-*`) استفاده می‌شود و `ml` و `mr` ممنوع است.
- تاریخ‌ها در فارسی شمسی با `Intl.DateTimeFormat('fa-IR-u-ca-persian', {timeZone: 'Asia/Tehran'})` نمایش داده می‌شوند و در tooltip مقدار ISO اصلی می‌آید. اعداد در فارسی با ارقام فارسی نمایش داده می‌شوند.
- فونت فارسی Vazirmatn است، به‌صورت self-hosted.

### 10.2 اجزای مشترک (Blade components)

`<x-status-badge>`، `<x-health-badge>`، `<x-secret-field>` (write-only با دکمهٔ «تغییر»)، `<x-copy-field>`، `<x-confirm-danger>` (تأیید با تایپ)، `<x-empty-state>`، `<x-error-panel :error>` (نمایش `message` و اقدام بر اساس `error_code`)، `<x-countdown>`، `<x-platform-icon>` و `<x-impersonation-banner>`.

### 10.3 Polling

- از polling با Alpine (`setInterval` و `fetch` به endpoint داخلی پنل) استفاده می‌شود. فاصله‌ها: provisioning هر ۳ ثانیه، connect session هر ۲ ثانیه فقط در صفحهٔ بازگشت، health هنگام باز شدن جزئیات.
- WebSocket و SSE فعلاً لازم نیستند.

### 10.4 نگاشت `error_code` به اقدام در UI

| error_code | اقدام پیشنهادی در UI |
|---|---|
| `CONNECT_PERSONAL_ACCOUNT_NOT_SUPPORTED` | لینک راهنمای «تبدیل به اکانت Business یا Creator» |
| `CONNECT_NO_ELIGIBLE_PAGE` | راهنمای «اتصال اینستاگرام به Page فیسبوک» و دکمهٔ «تلاش دوباره» |
| `CONNECT_CANCELLED` | «اتصال لغو شد» و دکمهٔ «تلاش دوباره» |
| `CONNECT_ACCOUNT_MISMATCH` | «با اکانت @X وارد شوید» (نام کاربری از جزئیات اکانت) |
| `CONNECT_LOGIN_METHOD_MISMATCH` | dialog «قطع و اتصال دوباره» |
| `CONNECT_SESSION_EXPIRED` | «شروع دوباره» |
| `ACCOUNT_NEEDS_RECONNECT` | دکمهٔ «اتصال مجدد» |
| `FEATURE_REQUIRES_FACEBOOK_LOGIN` | توضیح و دکمهٔ «اتصال با Facebook Login» |
| `FEATURE_DISABLED_FOR_TENANT` | لینک به تنظیمات |
| `SERVICE_UNAVAILABLE` / `OUTCOME_UNKNOWN` | «چند لحظه بعد دوباره تلاش کنید» و نمایش `request_id` برای پشتیبانی |
| سایر موارد | `message` به‌اضافهٔ `request_id` |

### 10.5 دسترس‌پذیری

ناوبری با کیبورد، `aria-live` برای نتیجهٔ polling، کنتراست AA، و برچسب‌گذاری کامل فرم‌ها.

---

## 11. پیاده‌سازی Laravel

### 11.1 ساختار

```
app/
  Services/SocialHub/
    SocialHubClient.php          # base: Http::baseUrl()->withToken()->timeout()->retry()
    AdminApi.php                 # /api/v1/admin/*
    TenantApi.php                # /api/v1/social/* with X-On-Behalf-Of-Tenant
    ActorSigner.php              # X-Actor-* + HMAC signature
    Dto/                         # TenantSummary, SocialApp, ConnectSession, Account, Health, ApiError ...
    Exceptions/SocialHubException.php   # carries error_code, message, details, request_id, status
  Http/Controllers/Ops/          # Dashboard, Tenants, Workspaces, SocialApps, Branding, Webhooks, Accounts, ConnectSessions, Publications, Platforms, Audit, Users
  Http/Controllers/App/          # Connections, ConnectReturn, PageSelection, Settings, ApiKeys, Webhook, Developers
  Http/Middleware/               # SetLocale, EnsureTwoFactor, ResolveTenant, Impersonation
  Policies/                      # per resource, mirrors Appendix A
  Models/                        # User, TenantMembership, PanelAuditLog
resources/views/
  layouts/ops.blade.php, layouts/app.blade.php
  components/…                   # §10.2
  ops/…, app/…
lang/fa/*.php, lang/en/*.php
config/socialhub.php             # base_url, service_token, actor_hmac_key, timeouts
routes/web.php                   # /ops/* (auth, 2fa, role:operator|support|super_admin), /app/* (auth, membership)
```

### 11.2 کلاینت

- از `Http::baseUrl(config('socialhub.base_url'))->withToken(config('socialhub.service_token'))` استفاده می‌شود، با `acceptJson`، timeout ده‌ثانیه‌ای، و retry دو بار فقط برای GET روی 502، 503 و خطای اتصال.
- header `Accept-Language` از `app()->getLocale()` گرفته می‌شود.
- هر پاسخ خطا به `SocialHubException` با فیلدهای `error_code`، `message`، `details` و `request_id` تبدیل می‌شود. handler سراسری Laravel آن را با `<x-error-panel>` (و برای درخواست‌های AJAX به‌صورت JSON) نمایش می‌دهد.
- `GET /platforms` و `GET /admin/platforms` به مدت ۶۰ ثانیه برای هر tenant و زبان cache می‌شوند.
- **هیچ** کلید upstream یا API key مشتری در config، دیتابیس یا لاگ پنل وجود ندارد.

### 11.3 دادهٔ پنل

| جدول | ستون‌ها |
|---|---|
| `users` | به‌اضافهٔ `two_factor_secret` (encrypted cast)، `two_factor_confirmed_at` و `locale` |
| `tenant_memberships` | `user_id`، `tenant_id` (UUID)، `role` (`tenant_owner`، `tenant_admin` یا `tenant_viewer`) و `invited_by` |
| `roles` و `permissions` | spatie |
| `panel_audit_logs` | `actor_id`، `action`، `target`، `ip`، `user_agent`، `metadata` و `created_at` |
| `invitations` | `email`، `tenant_id`، `role`، `token_hash` و `expires_at` |

### 11.4 احراز هویت

- Laravel Fortify یا پیاده‌سازی سبک خودمان: ورود با ایمیل و رمز. **2FA از نوع TOTP برای نقش‌های `/ops` اجباری است** و برای مشتری اختیاری.
- ورود پس از ۵ تلاش در دقیقه محدود می‌شود. session اپراتور پس از ۳۰ دقیقه بی‌کاری منقضی می‌شود.
- دعوت کاربر مشتری با لینک یک‌بارمصرف ۷۲ ساعته انجام می‌شود.

---

## 12. امنیت

1. **بدون دسترسی مستقیم به upstream:** پنل هیچ کلید upstream ندارد (§4).
2. **secretها write-only هستند:** master key، client secret، meta app secret، API key و webhook secret فقط یک بار (هنگام ساخت) یا هرگز نمایش داده می‌شوند. در فرم‌ها فقط «تنظیم‌شده ✓» و `last4` دیده می‌شود.
3. **عملیات خطرناک:** حذف tenant، حذف social app در حال استفاده، انتقال workspace، قطع اجباری و چرخش master key، همه با تایپ نام تأیید می‌شوند و audit دارند. برای `super_admin` درخواست دوبارهٔ 2FA (step-up) لازم است.
4. **impersonation:** فقط با شروع صریح، بنر ثابت، audit شروع و پایان، و انقضای خودکار ۳۰ دقیقه‌ای.
5. **CSRF و header:** CSRF با توکن پیش‌فرض Laravel. CSP سخت‌گیرانه، با `img-src` محدود به دامنهٔ relay و خود پنل.
6. **IP allowlist** اختیاری برای `/ops`.
7. **برند در UI** (قاعدهٔ §16 سند یکپارچه‌سازی، اعمال‌شده در پنل):
   - UI مشتری: هیچ اشاره‌ای به upstream.
   - UI اپراتور: فقط «سرویس بالادستی».
   - متن‌هایی که از upstream می‌آیند (راهنمای setup اپ‌ها، `last_error`، خطای انتشار) قبل از رسیدن به پنل در social-hub با `scrub_brand` پاک‌سازی می‌شوند.
   - تست `tests/Feature/BrandGuardTest.php` همهٔ فایل‌های `lang/*`، `resources/views/*` و خروجی render شدهٔ صفحه‌های اصلی (با `Http::fake`) را با regex نام upstream بررسی می‌کند.
8. **حریم خصوصی:** پنل متن پیام‌ها و کامنت‌ها را نمایش نمی‌دهد (غیرهدف نسخهٔ اول). لاگ پنل هیچ بدنهٔ پاسخ social-hub را نگه نمی‌دارد.

---

## 13. تست

| سطح | ابزار | پوشش |
|---|---|---|
| واحد | Pest | `ActorSigner`، نگاشت خطا به UI و DTOها |
| Feature | Pest با `Http::fake()` | هر controller و policy. سناریوهای خطا برای هر `error_code` مهم. impersonation. 2FA. |
| قرارداد | Pest + OpenAPI ادمین و عمومی social-hub | fixtureهای `Http::fake` از روی نمونه‌های OpenAPI تولید می‌شوند. اگر schema عوض شود، تست شکست می‌خورد. |
| مرورگر | Laravel Dusk (یا Playwright) | جریان کامل اتصال اینستاگرام با social-hub جعلی (بازگشت با `completed`، `awaiting_selection` و `failed`)، wizard افزودن social app، و ساخت tenant |
| برند | `BrandGuardTest` | §12، بند ۷ |
| social-hub | pytest | تست‌های Admin API، delegation (ایزوله‌سازی خودکار شامل delegation هم می‌شود: header مربوط به tenant A همراه با شناسه‌های B باید 404 بدهد)، بررسی دوبارهٔ نقش، و audit |

---

## 14. نقشهٔ راه

| فاز | محتوا | وابستگی | DoD |
|---|---|---|---|
| **PN0** | Admin API پایه در social-hub: توکن سرویس، امضای actor، delegation، `tenant_api_keys`، tenants CRUD و audit | فازهای P0 و P1 سند یکپارچه‌سازی | تست‌های pytest و ایزوله‌سازی delegation |
| **PN1** | اسکلت پنل: auth، 2FA، RBAC، layout راست‌به‌چپ و دوزبانه، `SocialHubClient` و اجزای مشترک | PN0 | ورود اپراتور و مشتری و `BrandGuardTest` |
| **PN2** | کنسول: tenantها و provisioning، و workspaceها (آزمون و مصرف) | PN1 | onboarding کامل (§9.1) بدون CLI |
| **PN3** | Social Applications و برندینگ، و اعمال پیش‌فرض app در connect session | PN2 و P3 سند یکپارچه‌سازی | wizard پنج‌مرحله‌ای و اتصال واقعی با app اختصاصی در staging |
| **PN4** | پنل مشتری: اتصال‌ها، جریان headless، انتخابگر Page، native و health | P3 | e2e در staging برای هر دو روش ورود |
| **PN5** | Webhookها: upstream (وضعیت، تحویل‌ها و redeliver)، قرنطینه، و webhook مشتری | P9 | §9.6 قابل اجرا از UI |
| **PN6** | داشبورد، پشتیبانی (sessionها و publicationها)، kill switch و مدیریت کاربران | PN2 تا PN5 | runbook پشتیبانی |
| **PN7** (اختیاری) | ویرایشگر پست، تقویم، inbox و کامنت | P5 تا P8 | جدا برنامه‌ریزی می‌شود |

---

## 15. سؤال‌های باز

| # | سؤال | پیش‌فرض تا تصمیم |
|---|---|---|
| Q1 | پنل در کدام repo ساخته شود: `codnegar`، social-manager یا اپ جدا؟ | اپ Laravel جدا با همان stack `codnegar` |
| Q2 | دامنهٔ پنل و API | `panel.<domain>` و `api.<domain>` |
| Q3 | آیا مشتری خودش بتواند قابلیت‌های FB را تغییر دهد یا فقط اپراتور؟ | مشتری می‌تواند، مگر اینکه اپراتور قفل کند (`locked_features`) |
| Q4 | ثبت‌نام خودکار مشتری یا فقط دعوت؟ | فقط دعوت |
| Q5 | phone handoff (QR) برای اتصال روی موبایل | خارج از نسخهٔ اول (نیازمند welcome screen و حالت standard) |
| Q6 | ریسک R-1 (صفحهٔ واسط upstream) در سند یکپارچه‌سازی | مسدودکنندهٔ go-live مربوط به PN4 |

---

## پیوست A: ماتریس دسترسی

| عملیات | super_admin | operator | support | tenant_owner | tenant_admin | tenant_viewer |
|---|---|---|---|---|---|---|
| مشاهدهٔ داشبورد | ✓ | ✓ | ✓ | — | — | — |
| ساخت، ویرایش و تعلیق tenant | ✓ | ✓ | — | — | — | — |
| حذف tenant | ✓ | — | — | — | — | — |
| provisioning (retry و rotate) | ✓ | ✓ | — | — | — | — |
| انتقال workspace | ✓ | — | — | — | — | — |
| workspaceها و master key | ✓ | — | — | — | — | — |
| Social Applications و برندینگ | ✓ | مشاهده | — | — | — | — |
| تنظیم پلتفرم و قابلیت برای tenant | ✓ | ✓ | — | قابلیت‌های FB* | قابلیت‌های FB* | — |
| API key مشتری | ✓ | ✓ | — | ✓ | — | — |
| Webhook upstream (sync، test و redeliver) | ✓ | ✓ | مشاهده | — | — | — |
| Webhook مشتری | ✓ | ✓ | مشاهده | ✓ | ✓ | مشاهده |
| اتصال و قطع اکانت | ✓ (impersonation) | ✓ (impersonation) | — | ✓ | ✓ | — |
| resync و repair-webhook | ✓ | ✓ | — | — | — | — |
| مشاهدهٔ اکانت‌ها و health | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| connect sessionها و publicationهای ناموفق | ✓ | ✓ | ✓ | خودش | خودش | خودش |
| kill switch پلتفرم | ✓ | — | — | — | — | — |
| audit | ✓ | ✓ | ✓ | — | — | — |
| مدیریت کاربران پنل | ✓ | دعوت کاربر مشتری | — | دعوت در tenant خودش | — | — |

\* مگر اینکه اپراتور قابلیت را قفل کرده باشد (Q3).

## پیوست B: نگاشت صفحه به API

| صفحه | API (social-hub) |
|---|---|
| `/ops` | `GET /admin/dashboard` |
| `/ops/tenants` | `GET/POST /admin/tenants` |
| `/ops/tenants/{id}` (تب‌ها) | `GET/PATCH /admin/tenants/{id}`، `…/provisioning*`، `…/platforms*`، `…/api-keys*`، `…/webhook-endpoint*`، `GET /admin/accounts?tenant_id=`، `GET /admin/connect-sessions?tenant_id=`، `GET /admin/publications?tenant_id=`، `GET /admin/audit-log?tenant_id=` |
| `/ops/workspaces*` | `/admin/workspaces*` |
| `/ops/social-apps` | `GET /admin/workspaces/{id}/social-apps` (برای هر workspace) |
| wizard افزودن social app | `POST …/social-apps`، `POST …/{app}/test`، `PUT …/social-apps/defaults` |
| `/ops/workspaces/{id}/branding` | `GET/PUT …/branding` |
| تب Webhook در workspace | `…/webhook*` |
| `/ops/webhook-events` | `GET /admin/webhook-events`، `POST …/reprocess` و `…/ignore` |
| `/ops/accounts` | `/admin/accounts*` |
| `/ops/platforms` | `GET/PUT /admin/platforms*` |
| `/ops/audit` | `GET /admin/audit-log` |
| `/app/connections` | `GET /social/platforms`، `GET /social/accounts` (delegation) |
| مودال اتصال | `POST /social/connect-sessions` |
| `/app/connections/return` | `GET /social/connect-sessions/{id}` |
| انتخابگر Page | `POST /social/connect-sessions/{id}/selection` |
| جزئیات اکانت | `GET /social/accounts/{id}`، `…/health` و `…/publishing-quota` |
| اتصال مجدد و قطع | `POST /social/accounts/{id}/reconnect`، `DELETE /social/accounts/{id}` |
| `/app/settings` | `GET/PUT /social/settings/instagram` و `/social/webhook-endpoint*` |
| API keyهای مشتری | `/admin/tenants/{id}/api-keys*` (از طریق پنل و با policy نقش `tenant_owner`) |
