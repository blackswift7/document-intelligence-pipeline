[English](../llm_baseline.md) · **فارسی**

<div dir="rtl">

# استخراج پایه با مدل زبانی محلی

مدل Qwen2.5-1.5B-Instruct است که به Q4_K_M GGUF فشرده شده و llama.cpp آن را با دو رشته‌ی CPU اجرا می‌کند. وزن‌های چهاربیتی در این Codespace جا می‌شوند و برای اجرا هم حافظه می‌ماند، ولی ممکن است کیفیت از وزن‌های کامل یا مدل بزرگ‌تر کمتر باشد. برنامه فقط به نشانی محلی IPv4 و پورت قابل‌تنظیم وصل می‌شود. متن قرارداد برای هیچ سرویس بیرونی فرستاده نمی‌شود.

- [مدل رسمی Qwen با مجوز Apache 2.0](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)
- [نسخه‌ی رسمی llama.cpp b13368](https://github.com/ggml-org/llama.cpp/releases/tag/b13368)

## مدل پیشنهادی

مدل Qwen2.5-7B-Instruct بهترین نتیجه را در [آزمون نهایی](results.md) دارد: F1 برابر 78.3% در برابر 72.6% برای مدل 1.5B. [روش انتخاب مدل](model_choice.md) را ببینید. فایل‌های آن 4.7 گیگابایت است. این دستورها مدل و برنامه‌ی CPU را دانلود و سرور را اجرا می‌کنند:

<div dir="ltr">

~~~bash
mkdir -p artifacts/llm/llama
REV=bb5d59e06d9551d752d08b292a50eb208b07ab1f
for PART in 1 2; do
  FILE="qwen2.5-7b-instruct-q4_k_m-0000$PART-of-00002.gguf"
  curl -fsSL "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/$REV/$FILE" -o "artifacts/llm/$FILE"
done
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13368/llama-b13368-bin-ubuntu-x64.tar.gz -o artifacts/llm/llama.tar.gz
tar -xzf artifacts/llm/llama.tar.gz -C artifacts/llm/llama
artifacts/llm/llama/llama-b13368/llama-server -m artifacts/llm/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf -c 4096 -np 1 --host 127.0.0.1 --port 8081
~~~

</div>

اگر GPU از نوع NVIDIA دارید، از دو بایگانی رسمی <code dir="ltr">ubuntu-cuda</code> همان نسخه، یعنی برنامه و کتابخانه‌های <code dir="ltr">cudart</code>، استفاده و <code dir="ltr">-ngl 99</code> را اضافه کنید. برای کامپیوتر کم‌حافظه یا بدون GPU، مدل 1.5B در بخش «تکرار اجرا» سبک‌تر است. بقیه‌ی این صفحه اولین آزمایش با همان مدل را شرح می‌دهد.

## طراحی آزمایش

همه‌ی نسخه‌ها از همان PDFهای توسعه‌ی مرحله‌ی 3 با بررسی SHA-256، متن کل PDF، سقف 6,000 نویسه، دمای 0، seed برابر 42 و سقف خروجی 240 توکن استفاده می‌کنند. سه نسخه هر بار یک بخش را تغییر می‌دهند:

| نسخه | پرامپت | متن ورودی |
| --- | --- | --- |
| baseline | فیلدها و نوع‌های پایه | ابتدای متن با شماره‌ی صفحه |
| guided_prompt | تعریف فیلدها و راهنمای موارد مبهم | ابتدای متن با شماره‌ی صفحه |
| guided_ranked | همان پرامپت راهنما | تکه‌های هم‌پوشان که با نشانه‌های قراردادی رتبه‌بندی شده‌اند |

رتبه‌بندی تکه‌ی اول را نگه می‌دارد و بعد نشانه‌های روشن طرف‌ها، قانون حاکم و مهلت عدم تمدید را در اولویت می‌گذارد. ترتیب متن و شماره‌ی صفحه‌ها حفظ می‌شود. این روش همیشه نتیجه‌ی یکسان می‌دهد و کم‌هزینه است، ولی ممکن است بیان غیرمعمول یا بند تقسیم‌شده بین تکه‌ها را نبیند و سقف متن هم شاهد را پنهان کند. شاهد متنی و اعتبارسنجی معنایی در مرحله‌های بعد آمد. حالت JSON و بررسی ساده‌ی قالب در هر سه نسخه یکی است.

نمره‌ی توسعه، تطابق دقیق مقدار با مرجع CUAD پس از یکسان‌سازی حروف و فاصله‌هاست. ترتیب طرف‌ها مهم نیست و نقشِ داخل گیومه در انتهای نام، اگر قابل تشخیص باشد، حذف می‌شود. تطابق روی مرجع null هم شمرده می‌شود؛ تطابق مقدارهای موجود و تعداد جواب‌های مثبت جداگانه گزارش می‌شوند. برچسب‌های unsupported کنار گذاشته می‌شوند و پاسخ نامعتبر برای همه‌ی فیلدها خطا حساب می‌شود. این اجرا فقط سه قرارداد دارد؛ پس نه نمره‌ها و نه زمان‌ها نشان نمی‌دهند کدام روش در حالت کلی بهتر است. زمان می‌تواند اثر گرم شدن و حافظه‌ی پرامپت را هم داشته باشد. از بخش آزمون استفاده نشده است.

## تکرار اجرا

از Codespace با Ubuntu و محیط Python معرفی‌شده در README استفاده کنید. اول مرجع‌های CUAD را بسازید و سه PDF کوچک را با دستورهای [داده‌ی CUAD](cuad.md) و [PDF و OCR](pdf_ocr.md) دانلود کنید. گزارش ثبت‌شده نسخه‌ی وزن‌ها، هش وزن‌ها و هش بایگانی برنامه را ثابت نگه می‌دارد.

<div dir="ltr">

~~~bash
mkdir -p artifacts/llm/llama
REV=$(.venv/bin/python -c 'import json; print(json.load(open("evaluation/llm_dev_smoke.json"))["model_revision"])')
printf '%s\n' "$REV" > artifacts/llm/model-revision
curl -fsSL "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/$REV/qwen2.5-1.5b-instruct-q4_k_m.gguf" -o artifacts/llm/model.gguf
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13368/llama-b13368-bin-ubuntu-x64.tar.gz -o artifacts/llm/llama.tar.gz
sha256sum artifacts/llm/model.gguf artifacts/llm/llama.tar.gz
tar -xzf artifacts/llm/llama.tar.gz -C artifacts/llm/llama
artifacts/llm/llama/llama-b13368/llama-server -m artifacts/llm/model.gguf -ngl 0 -t 2 -c 4096 -np 1 --host 127.0.0.1 --port 8081
~~~

</div>

وقتی سرور آماده شد، در ترمینال دیگری اجرا کنید:

<div dir="ltr">

~~~bash
.venv/bin/python -m document_intelligence.llm_extraction data/cuad/pdf-smoke/contract-1.pdf --variant guided_ranked
.venv/bin/python scripts/smoke_llm.py
.venv/bin/python -m unittest discover -s tests -v
~~~

</div>

در پایان، در ترمینال سرور Ctrl+C بزنید. پیش‌بینی‌های خام، وزن‌ها و گزارش اجرا در مسیر نادیده‌گرفته‌شده‌ی <code dir="ltr">artifacts/llm/</code> می‌مانند. [خلاصه‌ی ثبت‌شده](../../evaluation/llm_dev_smoke.json) تعدادها برای هر فیلد، زمان و مصرف توکن را نگه می‌دارد.

## اجرای مشاهده‌شده در Codespace

| نسخه | پاسخ معتبر | تطابق دقیق فیلد | تطابق دقیق مقدارهای موجود | زمان مدل (ثانیه) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1/3 | 3/15 | 3/13 | 152.33 |
| guided_prompt | 3/3 | 8/15 | 6/13 | 142.86 |
| guided_ranked | 3/3 | 7/15 | 5/13 | 126.99 |

پرامپت پایه در دو پاسخ مختلف برای مهلت و طرف‌ها نوع داده‌ی ناسازگار داد. با این قاعده‌ی تطابق، فیلد طرف‌ها در هیچ نسخه‌ای تطابق دقیق نداشت. نسخه‌ی رتبه‌بندی‌شده در این اجرا سریع‌تر بود و نسبت به همان پرامپت روی ابتدای متن یک تطابق دقیق کمتر داشت. فقط با این نمونه تنظیم نهایی را انتخاب نکنید.

</div>
