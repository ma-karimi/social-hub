# اتصال حساب اینستاگرام

## تنظیم سرویس

- مهاجرت را با `alembic upgrade head` اجرا کنید.
- `INSTAGRAM_PUBLIC_BASE_URL` را روی origin عمومی HTTPS سرویس تنظیم کنید، مثل `https://social.example.com`. یک `ENCRYPTION_KEY` ثابت برای همهٔ پردازه‌ها تنظیم کنید.
- برای هر tenant یک پروفایل اختصاصی و API key محدود به همان پروفایل در Zernio آماده کنید. شناسهٔ tenant، شناسهٔ پروفایل، کلید و originهای مجاز اپ مشتری را در `ZERNIO_TENANT_BINDINGS` ثبت کنید. نمونه در `.env.example` است. کلیدهای Zernio را از Secret Manager یا محیط اجرای سرویس تزریق کنید.
- پراکسی و Uvicorn را طوری تنظیم کنید که URL خام درخواست‌های OAuth و وضعیت نشست را در access log ثبت نکنند. برای Uvicorn از `--no-access-log` استفاده کنید.

## از پنل Social Hub

به `/app/connections` بروید، کلید API tenant را وارد کنید و «اتصال اینستاگرام» را بزنید. پس از تأیید در اینستاگرام، پنل نتیجه را در `/app/connections/return` نمایش می‌دهد. کلید در مرورگر ذخیره نمی‌شود. کوکی موقت فقط نشست بازگشت را نگه می‌دارد.

## از نرم‌افزار مشتری

بک‌اند مشتری نشست را شروع می‌کند. API key باید در بک‌اند بماند.

```bash
curl -X POST 'https://social.example.com/api/v2/social/connect-sessions' \
  -H "X-API-Key: $SOCIAL_HUB_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"platform":"instagram","return_url":"https://customer.example/integrations/instagram/return"}'
```

پاسخ `201` شامل `connect_token`، `authorize_url`، `expires_at` و وضعیت `authorizing` است. توکن نشست را در session سمت سرور کاربر ذخیره و مرورگر را به `authorize_url` هدایت کنید. کاربر در اینستاگرام تأیید می‌کند. Social Hub اتصال را بررسی و سپس مرورگر را به همان `return_url` می‌فرستد. مقصد بازگشت می‌تواند پارامتر تطبیق دلخواه خود مشتری را داشته باشد.

پس از بازگشت، بک‌اند مشتری وضعیت قطعی را می‌خواند.

```bash
curl "https://social.example.com/api/v2/social/connect-sessions/$CONNECT_TOKEN" \
  -H "X-API-Key: $SOCIAL_HUB_API_KEY"
```

`completed` شامل `account_id` داخلی و `username` است. `failed` شامل `error_code` است. برای `expired` یا شکست اتصال، کاربر می‌تواند نشست تازه‌ای شروع کند. یک نشست باز حداکثر ۱۵ دقیقه اعتبار دارد. وضعیت قطعی پس از بازگشت از طریق همان API خوانده می‌شود.

این جریان برای Instagram Login و حساب‌های Business و Creator است. برای تست پذیرش staging هر دو مسیر را با حساب آزمایشی حرفه‌ای طی کنید و بازگشت موفق، انصراف و درخواست وضعیت با کلید tenant دیگر را بررسی کنید.
