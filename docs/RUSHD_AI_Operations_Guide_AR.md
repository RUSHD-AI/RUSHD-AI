# دليل التشغيل والإدارة
## RUSHD AI – المساعد الذكي للمشتريات الحكومية

**From Procurement Data to Smarter Decisions.**

إصدار الدليل: نوفمبر 2026

---

## 1. الغرض من الدليل

يوضح هذا الدليل طريقة تشغيل RUSHD AI والتحقق من جاهزيته وإيقافه بأمان، بالإضافة إلى إجراءات النسخ الاحتياطي والاستعادة.

هذا الدليل مخصص لبيئة التشغيل المحلية التي تم التحقق منها، وليس للنشر على خادم عام.

## 2. المكونات التقنية

| المكون | التقنية | الوظيفة |
|---|---|---|
| الواجهة الأمامية | React وVite | عرض لوحة المعلومات |
| الواجهة الخلفية | Python وFastAPI | معالجة الطلبات والتحليلات |
| قاعدة البيانات | MongoDB | تخزين بيانات المشتريات |
| تخطيط الأسئلة | LangGraph | توجيه الأسئلة للتحليل |
| الذكاء الاصطناعي | Ollama | دعم فهم الأسئلة |
| النموذج | qwen2.5-coder:1.5b | تخطيط الأسئلة |
## 3. مسارات المشروع وقاعدة البيانات

المسار الرئيسي للمشروع:

`D:\AI-Projects\procurement-ai-assistant`

قاعدة البيانات: `procurement_ai`

المجموعات:
- `procurements`
- `ingestion_progress`

عدد سجلات المشتريات المتوقع: **346,018**.

البيانات موجودة مسبقًا في MongoDB. تشغيل التطبيق لا يستورد ملف CSV تلقائيًا.

**تحذير:** لا تشغّل سكربتات إدخال البيانات لمجرد تشغيل التطبيق.
## 4. متطلبات التشغيل

الإصدارات التي تم التحقق منها على جهاز المشروع:

| المكون | الإصدار |
|---|---|
| Python | 3.12.10 |
| Node.js | 26.13.1 |
| npm | 11.20.0 |
| MongoDB Server | 8.0.34 |
| Ollama | 0.40.16 |
| نموذج Ollama | qwen2.5-coder:1.5b |

بيئة Python الافتراضية موجودة في `.venv`.

قد تختلف الإصدارات عند نقل المشروع إلى جهاز آخر.
## 5. عناوين الخدمات والمنافذ

| الخدمة | المنفذ | العنوان |
|---|---:|---|
| MongoDB | 27017 | 127.0.0.1 |
| Ollama API | 11434 | 127.0.0.1 |
| FastAPI | 8000 | http://127.0.0.1:8000 |
| واجهة التطوير | 5173 | http://127.0.0.1:5173 |
| معاينة الإنتاج | 4173 | http://127.0.0.1:4173 |

هذه الإعدادات مخصصة للتشغيل المحلي على جهاز المشروع.

## 6. فحص الخدمات قبل التشغيل

افتح PowerShell ونفّذ الأوامر التالية:

```powershell
Get-Service MongoDB
ollama list
Test-NetConnection 127.0.0.1 -Port 27017
Test-NetConnection 127.0.0.1 -Port 11434
```

تحقق من أن MongoDB تعمل وأن نموذج qwen2.5-coder:1.5b موجود في Ollama.

لا توقف MongoDB أو Ollama عند إغلاق التطبيق؛ فهما خدمتان أساسيتان منفصلتان عن عمليات الواجهة الخلفية والأمامية.

لا تنفذ تنزيلات أو تحديثات أو تثبيتات دون مراجعة المتطلبات والحجم والموافقة المسبقة.


## 7. تشغيل الواجهة الخلفية (Backend)

افتح نافذة Terminal مستقلة وسمّها:
`RUSHD AI - API`

انتقل إلى مجلد المشروع:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant"
```

شغّل FastAPI:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

عنوان الواجهة الخلفية: http://127.0.0.1:8000

توثيق API: http://127.0.0.1:8000/docs

فحص صحة الخدمة: http://127.0.0.1:8000/health

اترك نافذة التشغيل مفتوحة أثناء استخدام التطبيق.


## 8. تشغيل الواجهة الأمامية (Frontend)

افتح نافذة Terminal مستقلة وسمّها:
`RUSHD AI - Frontend`

انتقل إلى مجلد الواجهة الأمامية:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
```

شغّل واجهة التطوير:

```powershell
npm.cmd run dev -- --host 127.0.0.1
```

افتح المتصفح على:
http://127.0.0.1:5173

يجب تشغيل الواجهة الخلفية أولاً، مع إبقاء نافذتي Backend وFrontend مفتوحتين أثناء الاستخدام.


## 9. تشغيل نسخة الإنتاج التجريبية

يتطلب التشغيل وجود بناء إنتاج في مجلد `frontend\dist`.

لإنشاء بناء الإنتاج، افتح Terminal ونفّذ:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
npm.cmd run build
```

بعد نجاح البناء، افتح نافذة Terminal مستقلة وسمّها:
`RUSHD AI - Production Preview`

نفّذ:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

عنوان المعاينة: http://127.0.0.1:4173

هذه معاينة محلية لبناء الإنتاج، وليست إعدادًا للنشر على خادم عام.


## 10. إيقاف التطبيق بأمان

أوقف كل عملية من نافذة Terminal التي تشغّلها باستخدام Ctrl + C.

| النافذة | الإجراء |
|---|---|
| RUSHD AI - API | اضغط Ctrl + C |
| RUSHD AI - Frontend | اضغط Ctrl + C |
| RUSHD AI - Production Preview | اضغط Ctrl + C |

إذا لم تكن خدمة Production Preview قيد التشغيل، فلا حاجة إلى إيقافها.

**خدمات يجب عدم إيقافها عند إغلاق التطبيق:**
- MongoDB Server
- Ollama

هذه الخدمات منفصلة عن عمليات واجهة التطبيق. لا تستخدم taskkill لإيقاف جميع عمليات Python أو Node.js، ولا تعتمد على أرقام PID قديمة.


## 11. التحقق من جاهزية النظام

نفّذ الفحوص التالية من نافذة PowerShell مستقلة:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/health"
(Invoke-WebRequest "http://127.0.0.1:5173" -UseBasicParsing).StatusCode
(Invoke-WebRequest "http://127.0.0.1:4173" -UseBasicParsing).StatusCode
Invoke-RestMethod "http://127.0.0.1:11434/api/tags"
```

النتائج المتوقعة:
- Backend يعيد status بقيمة ok.
- قاعدة البيانات procurement_ai.
- عدد سجلات المشتريات 346018.
- الواجهة الأمامية تعيد HTTP 200 عند تشغيلها.
- نموذج Ollama يظهر ضمن قائمة النماذج.

عدم تشغيل Production Preview ليس خطأ إذا كان الاستخدام مقتصرًا على واجهة التطوير.


## 12. النسخ الاحتياطي لقاعدة البيانات

أداة النسخ الاحتياطي mongodump موجودة في:

`D:\AI-Tools\MongoDB-Database-Tools\100.20.1\mongodb-database-tools-windows-x86_64-100.20.1\bin`

مجلد حفظ النسخ:

`D:\AI-Projects\procurement-ai-assistant-backups`

لإنشاء نسخة جديدة، افتح PowerShell ونفّذ:

```powershell
$Bin = "D:\AI-Tools\MongoDB-Database-Tools\100.20.1\mongodb-database-tools-windows-x86_64-100.20.1\bin"
$Dump = Join-Path $Bin "mongodump.exe"
$Root = "D:\AI-Projects\procurement-ai-assistant-backups"
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Backup = Join-Path $Root "mongodb-procurement-ai-$Stamp"
& $Dump --uri="mongodb://127.0.0.1:27017" --db="procurement_ai" --gzip --out="$Backup"
if ($LASTEXITCODE -ne 0) { throw "Backup failed." }
Write-Host "Backup created: $Backup" -ForegroundColor Green
```

بعد الإنشاء، تحقق من وجود ملفات BSON وMetadata، وافحص ملفات GZIP وJSON، واحفظ بصمات SHA256.

نجاح أمر النسخ وحده لا يثبت قابلية الاستعادة؛ يجب إجراء اختبار استعادة إلى قاعدة منفصلة.

النسخة التي اجتازت اختبار الاستعادة في هذا المشروع موجودة في:

`D:\AI-Projects\procurement-ai-assistant-backups\mongodb-procurement-ai-20261119-142612`


## 13. الاستعادة التجريبية والتحقق

يجب إجراء اختبار الاستعادة إلى قاعدة اختبار جديدة ومستقلة، وليس إلى قاعدة الإنتاج procurement_ai.

**تحذير:** قاعدة الاختبار procurement_ai_restore_test مستخدمة بالفعل في الاختبار المنفذ بتاريخ 19 نوفمبر 2026. استخدم اسمًا جديدًا وفريدًا عند تنفيذ اختبار مستقبلي، ولا تعِد الاستعادة إلى قاعدة موجودة.

أنشئ اسم قاعدة اختبار جديدًا:

```powershell
$TargetDB = "procurement_ai_restore_test_$((Get-Date).ToString("yyyyMMdd_HHmmss"))"
```

نفّذ محاكاة الاستعادة أولًا باستخدام --dryRun. هذه المحاكاة لا تستورد المستندات، ومن الطبيعي أن تعرض صفر مستندات مستعادة.

بعد مراجعة المحاكاة، نفّذ الاستعادة الفعلية إلى قاعدة الاختبار باستخدام --nsFrom و--nsTo.

```powershell
$Bin = "D:\AI-Tools\MongoDB-Database-Tools\100.20.1\mongodb-database-tools-windows-x86_64-100.20.1\bin"
$Restore = Join-Path $Bin "mongorestore.exe"
$BackupPath = "D:\PATH\TO\THE\BACKUP"
$RestoreArgs = @("--uri=mongodb://127.0.0.1:27017", "--gzip", "--dir=$BackupPath", "--dryRun", "--nsFrom=procurement_ai.*", "--nsTo=$TargetDB.*")
& $Restore @RestoreArgs
if ($LASTEXITCODE -ne 0) { throw "Restore dry run failed." }
$RestoreArgs = @("--uri=mongodb://127.0.0.1:27017", "--gzip", "--dir=$BackupPath", "--verbose", "--stopOnError", "--nsFrom=procurement_ai.*", "--nsTo=$TargetDB.*")
& $Restore @RestoreArgs
if ($LASTEXITCODE -ne 0) { throw "Actual restore failed." }
```

استبدل مسار النسخة الاحتياطية بالمسار الفعلي. لا تستخدم --drop، ولا تغيّر اسم قاعدة الإنتاج.

بعد الاستعادة، قارن عدد المستندات في كل مجموعة مع قاعدة الإنتاج، وتحقق من تطابق الفهارس وعينة من المستندات.

### نتيجة اختبار الاستعادة المسجلة

النسخة المختبرة: mongodb-procurement-ai-20261119-142612.

- procurements: عدد 346,018 مستندًا مستعادًا.
- ingestion_progress: عدد 70 مستندًا مستعادًا.
- إجمالي المستندات: 346,088.
- حالات فشل الاستعادة: صفر.
- تطابق أعداد المستندات والفهارس: PASS.
- مطابقة عينة من خمسة مستندات بعد معالجة مقارنة NaN: PASS.

تمت الاستعادة إلى قاعدة منفصلة، ولم تتغير قاعدة الإنتاج.

لا تحذف قاعدة الاختبار الحالية إلا بعد مراجعة مستقلة وموافقة صريحة.


## 14. ملاحظات تشغيلية مهمة

- لا تشغّل عمليات استيراد CSV عند بدء التطبيق.
- لا تحذف ملف CSV الأصلي أو تنقله.
- لا تنقل ملفات تخزين MongoDB أثناء تشغيل الخدمة.
- لا تغيّر إعدادات الاتصال أو المنافذ دون مراجعة.
- لا تشارك ملفات تحتوي على كلمات مرور أو أسرار.
- محادثات المستخدم محفوظة مؤقتًا في ذاكرة Backend وليست تخزينًا دائمًا في MongoDB.
- إعادة تشغيل Backend تؤدي إلى فقدان جلسات المحادثة الموجودة في الذاكرة.
- يستخدم التحليل الزمني تاريخ إنشاء أمر الشراء بسبب مشكلات جودة في بعض تواريخ الشراء الأصلية.

## 15. حدود النشر والاستخدام

الإعدادات الموثقة في هذا الدليل مخصصة للتشغيل المحلي على جهاز المشروع.

قبل نشر النظام على شبكة خارجية أو خادم عام، يجب إجراء مراجعة مستقلة تشمل:
- المصادقة وصلاحيات المستخدمين.
- حماية الاتصالات والبيانات.
- إدارة الأسرار ومفاتيح الوصول.
- إعدادات الشبكة وCORS.
- المراقبة وسجلات الأخطاء.
- التخزين الدائم للمحادثات عند الحاجة.
- النسخ الاحتياطي والاستعادة والتعافي.

لا تعتبر إعدادات التشغيل المحلية إعدادًا إنتاجيًا آمنًا للنشر العام.

---

**RUSHD AI – Government Procurement Intelligence Assistant**

*From Procurement Data to Smarter Decisions.*
