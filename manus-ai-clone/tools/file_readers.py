# ============================================================
# tools/file_readers.py — قارئات الملفات الذكية
# ============================================================
"""
قارئات الملفات لاستخراج النص من أنواع مختلفة:
- PDF (pypdf)
- Word DOCX (python-docx)
- نصي TXT
- Markdown MD
- CSV (csv مدمج)

كل قارئ يستخرج النص + يحفظ metadata (اسم الملف، رقم الصفحة).
"""

from __future__ import annotations

import csv
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


# ============================================================
# قارئ PDF
# ============================================================
def read_pdf(file_path: str) -> List[Dict[str, str]]:
    """
    استخراج النص من ملف PDF — يرجع قائمة {text, page_number}.

    يستخدم pypdf (مجاني، مفتوح المصدر).
    إذا لم يكن مثبتاً، يستخدم pdfminer.six كبديل.
    """
    pages: List[Dict[str, str]] = []

    # --- المحاولة 1: pypdf ---
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            text = text.strip()
            if text:
                pages.append({
                    "text": text,
                    "page_number": str(i),
                    "file_type": "pdf",
                })
        logger.info(f"[PDF] {file_path}: {len(pages)} صفحات (pypdf)")
        return pages
    except ImportError:
        logger.warning("pypdf غير مثبت — محاولة pdfminer.six")
    except Exception as e:
        logger.warning(f"[PDF] فشل pypdf لـ {file_path}: {e}")

    # --- المحاولة 2: pdfminer.six ---
    try:
        from pdfminer.high_level import extract_text as pdfminer_extract
        from pdfminer.layout import LAParams
        from pdfminer.pdfpage import PDFPage
        from pdfminer.pdfinterp import PDFResourceManager, PDFPageInterpreter
        from pdfminer.converter import TextConverter
        from io import StringIO

        # استخراج صفحة بصفحة
        rsrcmgr = PDFResourceManager()
        with open(file_path, "rb") as fp:
            for i, page in enumerate(PDFPage.get_pages(fp), 1):
                retstr = StringIO()
                device = TextConverter(rsrcmgr, retstr, laparams=LAParams())
                interpreter = PDFPageInterpreter(rsrcmgr, device)
                interpreter.process_page(page)
                text = retstr.getvalue().strip()
                if text:
                    pages.append({
                        "text": text,
                        "page_number": str(i),
                        "file_type": "pdf",
                    })
                device.close()
        logger.info(f"[PDF] {file_path}: {len(pages)} صفحات (pdfminer)")
        return pages
    except ImportError:
        logger.warning("pdfminer.six غير مثبت أيضاً")
    except Exception as e:
        logger.warning(f"[PDF] فشل pdfminer لـ {file_path}: {e}")

    # --- المحاولة 3: pdftotext (CLI tool) ---
    try:
        import subprocess
        result = subprocess.run(
            ["pdftotext", "-layout", file_path, "-"],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and result.stdout.strip():
            # pdftotext لا يدعم أرقام الصفحات بسهولة — نضع النص كصفحة واحدة
            pages.append({
                "text": result.stdout.strip(),
                "page_number": "1",
                "file_type": "pdf",
            })
            logger.info(f"[PDF] {file_path}: 1 (pdftotext CLI)")
            return pages
    except FileNotFoundError:
        pass
    except Exception as e:
        logger.warning(f"[PDF] فشل pdftotext CLI: {e}")

    logger.error(f"[PDF] تعذّر قراءة {file_path} — لا يتوفر قارئ PDF")
    return pages


# ============================================================
# قارئ Word DOCX
# ============================================================
def read_docx(file_path: str) -> List[Dict[str, str]]:
    """
    استخراج النص من ملف Word DOCX.
    يستخدم python-docx.
    """
    pages: List[Dict[str, str]] = []

    try:
        from docx import Document

        doc = Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)

        # أيضاً استخراج النص من الجداول
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text = cell.text.strip()
                    if text:
                        paragraphs.append(text)

        full_text = "\n\n".join(paragraphs)
        if full_text:
            pages.append({
                "text": full_text,
                "page_number": "1",
                "file_type": "docx",
            })

        logger.info(f"[DOCX] {file_path}: {len(paragraphs)} فقرات")
    except ImportError:
        logger.error("python-docx غير مثبت — قم بتثبيته: pip install python-docx")
    except Exception as e:
        logger.error(f"[DOCX] فشل قراءة {file_path}: {e}")

    return pages


# ============================================================
# قارئ نصي TXT
# ============================================================
def read_txt(file_path: str) -> List[Dict[str, str]]:
    """
    قراءة ملف نصي TXT.
    يدعم ترميزات متعددة (UTF-8, Windows-1256 للعربية, cp1252).
    """
    pages: List[Dict[str, str]] = []

    encodings = ["utf-8", "utf-8-sig", "windows-1256", "cp1252", "latin-1"]
    text = None

    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                text = f.read()
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
        except Exception as e:
            logger.error(f"[TXT] فشل قراءة {file_path}: {e}")
            return pages

    if text and text.strip():
        pages.append({
            "text": text.strip(),
            "page_number": "1",
            "file_type": "txt",
        })
        logger.info(f"[TXT] {file_path}: {len(text)} حرف")

    return pages


# ============================================================
# قارئ Markdown MD
# ============================================================
def read_markdown(file_path: str) -> List[Dict[str, str]]:
    """
    قراءة ملف Markdown MD.
    يقرأ النص الخام مع الحفاظ على البنية.
    """
    pages: List[Dict[str, str]] = []

    try:
        encodings = ["utf-8", "utf-8-sig", "windows-1256", "latin-1"]
        text = None
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc) as f:
                    text = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if text and text.strip():
            pages.append({
                "text": text.strip(),
                "page_number": "1",
                "file_type": "md",
            })
            logger.info(f"[MD] {file_path}: {len(text)} حرف")
    except Exception as e:
        logger.error(f"[MD] فشل قراءة {file_path}: {e}")

    return pages


# ============================================================
# قارئ CSV
# ============================================================
def read_csv_file(file_path: str) -> List[Dict[str, str]]:
    """
    قراءة ملف CSV — يحوله لنص وصفي.
    """
    pages: List[Dict[str, str]] = []

    try:
        encodings = ["utf-8", "utf-8-sig", "windows-1256", "latin-1"]
        rows_text = None

        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc, newline="") as f:
                    reader = csv.reader(f)
                    rows = list(reader)
                    if rows:
                        # تحويل الصفوف لنص مقروء
                        lines = []
                        for i, row in enumerate(rows):
                            lines.append(" | ".join(str(cell) for cell in row))
                        rows_text = "\n".join(lines)
                    break
            except (UnicodeDecodeError, UnicodeError):
                continue

        if rows_text and rows_text.strip():
            pages.append({
                "text": rows_text.strip(),
                "page_number": "1",
                "file_type": "csv",
            })
            logger.info(f"[CSV] {file_path}: {len(rows)} صفوف")
    except Exception as e:
        logger.error(f"[CSV] فشل قراءة {file_path}: {e}")

    return pages


# ============================================================
# القارئ الرئيسي — يكتشف النوع تلقائياً
# ============================================================
def read_file(file_path: str) -> List[Dict[str, str]]:
    """
    القارئ الرئيسي — يكتشف نوع الملف من الامتداد ويستدعي القارئ المناسب.

    يرجع قائمة من {text, page_number, file_type}.
    """
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        return read_pdf(file_path)
    elif ext == ".docx":
        return read_docx(file_path)
    elif ext == ".txt":
        return read_txt(file_path)
    elif ext == ".md":
        return read_markdown(file_path)
    elif ext == ".csv":
        return read_csv_file(file_path)
    else:
        # محاولة قراءة كنص
        logger.warning(f"نوع غير معروف: {ext} — محاولة قراءة كنص")
        return read_txt(file_path)


# ============================================================
# الأنواع المدعومة
# ============================================================
SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".txt", ".md", ".csv"]


def is_supported(file_path: str) -> bool:
    """تحقق إذا كان نوع الملف مدعوماً."""
    return Path(file_path).suffix.lower() in SUPPORTED_EXTENSIONS


def find_files_in_directory(directory: str) -> List[str]:
    """
    البحث عن كل الملفات المدعومة في مجلد (بشكل متكرر).
    """
    supported = set(SUPPORTED_EXTENSIONS)
    found = []

    for root, dirs, files in os.walk(directory):
        for f in files:
            if Path(f).suffix.lower() in supported:
                found.append(os.path.join(root, f))

    return sorted(found)
