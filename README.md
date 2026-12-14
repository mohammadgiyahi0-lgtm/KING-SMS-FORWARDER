# KING SMS CONNECT — پروژه کامل

| بخش | پوشه | تکنولوژی |
|---|---|---|
| سرور آنلاین + ربات تلگرام + API ادمین | `supabase/` | Deno/TypeScript، grammY، PostgreSQL |
| داشبورد وب مرکزی | `dashboard/index.html` | HTML/JS تک‌فایل (فارسی، راست‌چین، روشن/تاریک) |
| کلاینت ویندوز (مودم 4G + ورود دستی) | `client_windows/` | Python 3.10+، tkinter، pyserial |
| کلاینت اندروید | `client_android/` | Kotlin، WorkManager، Android Keystore |
| تست دودی و آزمون پذیرش سرور | `scripts/smoke_test.sh`, `scripts/acceptance_test.sh` | bash/curl |
| بکاپ رمزنگاری‌شده و بازیابی | `scripts/backup.sh`, `scripts/restore.sh` | pg_dump + openssl |
| تست پارسر پیامک و منطق تأیید مالی (۷۲ تست) | `supabase/functions/king-sms-server/*_test.ts` | `deno test` |
| تست یکپارچه سرور (۳۰۱ بررسی، روی DB شبیه‌سازی‌شده در حافظه) | `tests/integration.cjs` | `npm i typescript && node tests/integration.cjs` |
| تست رابط داشبورد در مرورگر واقعی (بک‌اند ساختگی) | `tests/dashboard_ui.cjs` | `npm i playwright` ← `node tests/dashboard_ui.cjs` |
| تست رمزگشایی PDU و پیامک چندبخشی مودم | `client_windows/test_pdu.py` | `python test_pdu.py` |
| پایش خودکار (دیسک، دیتابیس، صف، آفلاین، بکاپ) | `scripts/healthcheck.sh` | bash + cron |
| کارگاه آفلاین (بدون سرور و اینترنت) | `scripts/workshop.cjs` | `node scripts/workshop.cjs` ← `docs/OFFLINE_AND_ONLINE.md` |
| آنلاین‌سازی با یک دستور | `scripts/go_online.sh` | `--gen-env` ← `--check` ← `--apply <ref>` |
| نسخه‌گذاری و انتشار | `CHANGELOG.md`, `scripts/release_tools.py` | تگ `vX.Y.Z` ← Release خودکار |
| CI | `.github/workflows/ci.yml` | GitHub Actions |
| مستندات | `docs/` | معماری، عملیات، راهنمای اپراتور، ER دیتابیس، برنامه و گزارش آزمون، قوانین پارسر، ساخت اندروید |
| ساخت exe و نصاب ویندوز | `client_windows/build_exe.bat`, `installer.iss` | PyInstaller + Inno Setup 6 |

## 🛟 پشتیبانی و ارتباط با مدیریت
| | |
|---|---|
| 👤 پشتیبانی و ارتباط با مدیریت | [@Kingadminvpnn](https://t.me/Kingadminvpnn) |
| 🤖 ربات فروش کانفیگ | [@Kingvppnbot](https://t.me/Kingvppnbot) |
| 📢 کانال اطلاعیه‌ها | [@kingvppnn](https://t.me/kingvppnn) |
| 🦅 گروه قلمرو عقاب | [@EagleEmpireChat](https://t.me/EagleEmpireChat) |
| 🎁 ربات فروش کانفیگ برای همه | [@KINGRobattbot](https://t.me/KINGRobattbot) |

🚀 تست رایگان ۳ روزه

این پیوندها در پایین داشبورد، تب «پشتیبانی» برنامه‌ی ویندوز و پایین صفحه‌ی «راهنما»ی اندروید هم هست.

## اتصال ربات فروش (قفل فعال‌سازی)
هر ربات یک فروشگاه است: کد فعال‌سازی `KS-XXXX-XXXX-XXXX` را با کلید API خودش می‌سازد و راستی‌آزمایی می‌کند، و پیامک‌های بانکی را از وب‌هوک (`sms.received`) می‌گیرد. برنامه‌ها بدون این کد قفل‌اند. راهنما: [`docs/BOT_INTEGRATION.md`](docs/BOT_INTEGRATION.md).

## نمایی از داشبورد
تصاویر نمونه (با داده‌ی ساختگی) در `docs/screenshots/`: نمای کلی (روشن/تاریک)، دستگاه‌ها، بررسی دستی و نسخه موبایل. داشبورد دکمه تغییر تم (🌓) دارد.

## ۱) سرور
1. `supabase db push` (یا اجرای به‌ترتیب `supabase/migrations/001_schema.sql` ← `002_source_ref.sql` ← `003_rate_limits.sql` ← `004_all_banks_feed.sql` ← … ← `009_token_age.sql` در SQL Editor)
2. کاربر مالک ربات: `insert into allowed_users (telegram_id, username, role) values (<ID>, 'me', 'owner');`
3. `.env` از روی `.env.example` → `supabase secrets set --env-file .env`
   (`DATA_KEY` را با `openssl rand -base64 32` بسازید؛ `DASHBOARD_ORIGIN` آدرس دامنه داشبورد است.)
4. `supabase functions deploy king-sms-server --no-verify-jwt`
5. وب‌هوک تلگرام (دستور بالای `index.ts`) + cron (انتهای اسکیما)
6. در ربات: `/addsender NAME` ← `/newcode`

## ۲) داشبورد
1. در Supabase > Authentication > Users یک کاربر بسازید، سپس:
   `insert into staff (user_id, role) select id, 'owner' from auth.users where email='you@example.com';`
2. در `dashboard/index.html` مقدار `SUPABASE_URL` و `SUPABASE_ANON_KEY` را بگذارید.
3. فایل را روی هر هاست استاتیک (دامنه اختصاصی + HTTPS) بگذارید و همان دامنه را در `DASHBOARD_ORIGIN` ست کنید.

## ۳) کلاینت ویندوز
```
cd client_windows
pip install -r requirements.txt
py king_sms_client.py
```
تنظیمات ← آدرس سرور ← «جفت‌سازی با کد» (کد را از `/newcode` یا داشبورد بگیرید) ← پورت مودم‌ها (برای چند مودم با کاما: `COM5,COM7`؛ هر مودم با نام پورتش به‌عنوان منبع ثبت می‌شود) ← فعال‌سازی مودم ← ذخیره. دکمه‌های «تست مودم» و «اتصال مجدد مودم‌ها» در همان صفحه است. لاگ برنامه (بدون متن پیامک/توکن): `%APPDATA%\KingSMS\app.log`.
برای exe و نصب‌کننده: `build_exe.bat` (خروجی `dist\KingSMS.exe` و، اگر Inno Setup نصب باشد، `dist\KingSMS-Setup-<نسخه>.exe`).

## ۴) کلاینت اندروید
پوشه `client_android` را در Android Studio باز کنید (Gradle wrapper را خودش می‌سازد) ← Run.
در برنامه: آدرس سرور + کد جفت‌سازی ← «درخواست مجوز» ← تنظیمات باتری را مستثنی کنید.

## بعد از نصب
- `deno test supabase/functions/king-sms-server/` ← سپس `scripts/acceptance_test.sh` ← سپس جدول `docs/TEST_PLAN.md`.
- برای عملیات روزمره، بکاپ، پایش و عیب‌یابی: `docs/OPERATIONS.md`. آموزش کار روزانه‌ی اپراتورها: `docs/OPERATOR_GUIDE.md`. اتصال سیستم فروشگاه (کلید API هر فروشگاه، وب‌هوک امضاشده): `docs/ORDERS_API.md`. ساختار دیتابیس: `docs/DATABASE_ER.md` (بازتولید: `python3 scripts/gen_er.py > docs/DATABASE_ER.md`). نتیجه‌ی آزمون‌ها: `docs/TEST_REPORT.md`.

## قابلیت‌های تکمیلی
- **همه‌ی بانک‌ها + فوروارد به ربات:** کشف فرستنده‌ها از گوشی/مودم، «انتخاب همه» در داشبورد، فوروارد هر پیام بانک به تلگرام (کارت ماسک، رمز یکبارمصرف پنهان)، دکمه‌های تأیید/رد در ربات، گزارش روزانه، سقف تأیید خودکار، QR جفت‌سازی، اعلان صوتی و PWA — راهنما: `docs/BANKS_AND_FEED.md`.
- **بازیابی پیامک اندروید:** قبل از هر همگام‌سازی، صندوق پیامک گوشی (۲۴ ساعت اخیر یا از آخرین نقطه) برای پیامک‌های از دست‌رفته بررسی می‌شود؛ دکمه «بازیابی ۷ روز اخیر» هم در برنامه هست.
- **نسخه کلاینت:** در داشبورد «تنظیمات» حداقل نسخه مجاز را بگذارید؛ دستگاه‌های قدیمی‌تر در لیست نشان ⚠ می‌گیرند و خود برنامه هشدار نشان می‌دهد.
- **محدودیت نرخ جفت‌سازی** پایدار در دیتابیس است (`003_rate_limits.sql`)؛ بقیه مسیرها best-effort در حافظه‌اند.
- **داشبورد:** صفحه‌بندی (۵۰ تایی) برای پیامک‌ها/سفارش‌ها/ممیزی و بازخوانی خودکار نمای کلی، دستگاه‌ها و بررسی دستی.
- **پایش:** `scripts/healthcheck.sh` را با cron هر ۵ دقیقه اجرا کنید (راهنما: `docs/OPERATIONS.md`).

## نکات مهم
- هیچ‌کدام از بخش‌ها روی دستگاه/سرور واقعی اجرا و تست نشده‌اند. قبل از استفاده، آزمون‌های «معیارهای پذیرش» سند را در محیط تست اجرا کنید.
- پارسر پیامک (`parser.ts`، با ۱۰ تست) عمومی است؛ با نمونه پیامک واقعی بانک‌ها تنظیم شود.
- مبلغ‌ها به ریال؛ کنترل مانده بانکی پیش‌فرض روشن است و اولین پیامک هر کارت دستی تأیید می‌شود.
- `ok:true` در پاسخ `/sms` یعنی «ثبت شد»، نه «پرداخت تأیید شد».
- Gradle wrapper را Android Studio می‌سازد (راهنما: `docs/ANDROID_BUILD.md`)؛ امضای release با `scripts/make_keystore.sh`؛ حالت پایدار (Foreground) در اندروید داخل برنامه قابل روشن‌کردن است.
- قالب پیامک هر بانک را بدون تغییر کد از داشبورد تنظیم کنید: `docs/PARSER_RULES.md`.
- مودم در حالت PDU خوانده می‌شود (فارسی/UCS2، فرستنده الفبایی و پیامک‌های چندبخشی ادغام می‌شوند). چندبخشی ناقص تا ۳۰ دقیقه روی مودم می‌ماند و بعد ناقص تحویل و در سرور «نیازمند بررسی» می‌شود. با مودم واقعی خودتان حتماً تست کنید (برخی مدل‌ها PDU را متفاوت برمی‌گردانند).
- کلاینت اندروید دارای سرویس Foreground نیست؛ روی برخی گوشی‌ها (شیائومی، هوآوی…) باید Autostart و بهینه‌سازی باتری دستی غیرفعال شود.

## ویژگی‌های v2.3 — فهرست کامل: [CHANGELOG.md](CHANGELOG.md)
- 🔏 رسید QR قابل استعلام، 🧠 امتیاز اعتماد مشتری و سقف هوشمند (اختیاری)، 📉 نبض فروش. جزئیات: `docs/ADMIN_PANEL.md`.

## ویژگی‌های v2.2
- 🦅 پیام کامل ربات (برند، بانک، موجودی، تاریخ)، 🔎 جستجو، 🗂 گفتگوها، 📈 مقایسه، 📤 خروجی خودکار، 🤖 `reply_text`، 🔊 اعلان صوتی، 🙈 نمایش مخفی، 🧩 ویجت. جزئیات: `docs/ADMIN_PANEL.md`.

## ویژگی‌های v2.1
- 🔌 کانال‌های Slack/Bark/وب‌هوک با قالب و فیلتر، ✍️ قالب فید تلگرام، 📶 دو سیم‌کارت، 🔔 اعلان برنامه‌ی بانک (اختیاری)، 🔋 تاریخچه‌ی باتری. جزئیات: `docs/ADMIN_PANEL.md`.

## ویژگی‌های v2.0
- 🧪 کارگاه آفلاین و 🚀 آنلاین‌سازی با یک دستور (`docs/OFFLINE_AND_ONLINE.md`)، 🧾 رسید تصویری، 🛡 گوشی پشتیبان، 🧭 نمره‌ی سلامت.

## ویژگی‌های v1.9 (رادار، پیش‌بینی سکوت، تم عقاب)
- 📡 **رادار پشتیبانی** در داشبورد: پیامک‌های زنده با سفر هر پیامک، ردیف‌های مشکل‌دار قرمز چشمک‌زن، دکمه‌های سریع (تأیید دستی، ارسال دوباره به ربات، پیام آماده برای مشتری).
- 🔇 **پیش‌بینی سکوت دستگاه** با علت محتمل، و ⏰ هشدار پیامک معطل‌مانده در بررسی دستی (migration `014_radar_silence.sql`).
- 🗓 گزارش هفتگی با ساعات اوج، درصد تطبیق خودکار و مقایسه با هفته‌ی قبل.
- 🦅 تم «عقاب سلطنتی» (شب/طلایی) و لوگو در داشبورد، اندروید و ویندوز. جزئیات: `docs/ADMIN_PANEL.md`.

## ویژگی‌های v1.8
پیامک جعلی، حالت اضطراری فروش، گزارش روزانه/هفتگی، لینک/QR فعال‌سازی، پشتیبان‌گیری: `docs/BOT_INTEGRATION.md`.

## پنل مدیریت (v1.7)
ورود با شماره + کد مدیر، پیامک‌های فوروارد‌شده به ربات، مشتریان و مدیریت مدیران: `docs/ADMIN_PANEL.md`.

## نگهبان سلامت گوشی (v1.6)
اندروید در هر heartbeat باتری، اینترنت، دسترسی پیامک، بهینه‌ساز باتری و دسترسی اعلان را می‌فرستد. سرور اگر پیامک عملاً دریافت نمی‌شود هشدار تلگرام و رویداد `device.health` (و برای قطعی `device.offline` / `device.online`) به وب‌هوک ربات می‌فرستد؛ برنامه هم نوار 🟢/🟡/🔴 نشان می‌دهد. جزئیات: `docs/BOT_INTEGRATION.md`.
