[English](../pdf_ocr.md) · **فارسی**

<div dir="rtl">

# خواندن متن PDF و OCR

مسیر متنی با Poppler لایه‌ی متن داخل PDF را می‌خواند. مسیر OCR با Poppler یک تصویر خاکستری از صفحه می‌سازد و با Tesseract انگلیسی آن را می‌خواند. این دو مسیر مستقل نشان می‌دهند وقتی لایه‌ی متن PDF خالی یا غلط است، هر کدام چطور رفتار می‌کنند. OCR روی CPU اجرا می‌شود و به هیچ API نیاز ندارد.

هر مسیر رکوردهای JSON با شماره‌ی واقعی صفحه (از 1)، روش و متن استخراج‌شده برمی‌گرداند. صفحه‌های خالی حفظ می‌شوند. در OCR هر بار فقط یک تصویر صفحه در حافظه است و Tesseract به یک رشته‌ی OpenMP محدود است. هر اجرای ابزار 60 ثانیه مهلت دارد. مقدار پیش‌فرض 300 DPI زمان بیشتری می‌گیرد ولی متن ریز را واضح‌تر می‌کند. ترتیب متن در Poppler و Tesseract برای جدول‌ها و صفحه‌های چندستونی می‌تواند متفاوت باشد.

## نصب و استفاده

در Codespace با Ubuntu، از پوشه‌ی اصلی:

<div dir="ltr">

~~~bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-eng
.venv/bin/python -m pip install -e .
.venv/bin/python -m document_intelligence.pdf_extraction input.pdf --method native --max-pages 2
.venv/bin/python -m document_intelligence.pdf_extraction input.pdf --method ocr --max-pages 2 --dpi 300
.venv/bin/python -m unittest discover -s tests -v
~~~

</div>

برای استخراج کل PDF، گزینه‌ی سقف صفحه را حذف کنید. اگر Poppler یا Tesseract نصب نباشد، تست‌های وابسته رد می‌شوند. تست OCR به مدل انگلیسی Tesseract نیاز دارد.

## آزمایش کوچک توسعه

<div dir="ltr">

~~~bash
.venv/bin/python scripts/smoke_pdf_ocr.py
~~~

</div>

این اسکریپت از هر یک از سه بخش منبع CUAD قراردادِ توسعه با کوچک‌ترین شناسه را انتخاب می‌کند، PDFهای ثابت را دانلود می‌کند و دو صفحه‌ی اول هر کدام را مقایسه می‌کند. مرجع‌های آزمون نهایی را نمی‌خواند. PDFها و متن‌ها در مسیر نادیده‌گرفته‌شده‌ی <code dir="ltr">data/cuad/pdf-smoke/</code> ذخیره می‌شوند و خلاصه به‌طور پیش‌فرض در artifacts/pdf_ocr_smoke.json. [اجرای ثبت‌شده](../../evaluation/pdf_ocr_smoke.json) نسخه‌ها، هش PDFها، زمان‌ها، تعداد نویسه‌ها و میزان هم‌پوشانی واژه‌ها را در Codespace نگه می‌دارد.

توافق واژه‌ها برابر است با دو برابر تعداد واژه‌های مشترک، تقسیم بر مجموع واژه‌های دو متن، با شمردن تکرارها. این مقایسه ترتیب و بزرگی حروف را نادیده می‌گیرد؛ پس اگر هر دو روش یک چیز را جا بیندازند، امتیاز باز هم می‌تواند بالا باشد. این مشاهده‌ها رفتار و زمان اجرا را روی شش صفحه‌ی توسعه نشان می‌دهند. برای برآورد دقت OCR، متن مرجع دست‌نویس‌شده و نمونه‌ی نماینده‌تر لازم است.

</div>
