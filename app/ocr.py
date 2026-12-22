"""Read a prescription from a photo or PDF (M3 upload).

The text is only a draft: the patient checks and corrects it before anything is explained.
Nothing is stored. The uploaded file is deleted as soon as it has been read.

Needs: apt install tesseract-ocr tesseract-ocr-hin ; pip install pytesseract pymupdf pillow
"""
import os

MAX_MB = 10
MAX_PAGES = 3
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
LANGS = os.getenv("OCR_LANGS", "eng+hin")


def _ocr_image(img):
    import pytesseract
    from PIL import ImageOps

    img = ImageOps.exif_transpose(img)          # phone photos are often stored sideways
    img = img.convert("L")                       # grey
    if max(img.size) < 1600:                     # small photos read better when enlarged
        k = 1600 / max(img.size)
        img = img.resize((int(img.width * k), int(img.height * k)))
    img = ImageOps.autocontrast(img)
    return pytesseract.image_to_string(img, lang=LANGS, config="--psm 6")


def _read_pdf(path):
    import pymupdf as fitz
    from PIL import Image

    parts = []
    with fitz.open(path) as doc:
        for page in list(doc)[:MAX_PAGES]:
            text = page.get_text().strip()
            if len(text) >= 20:                  # a typed PDF: take its text directly
                parts.append(text)
            else:                                # a scanned PDF: read the page as a picture
                pix = page.get_pixmap(dpi=200)
                img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                parts.append(_ocr_image(img))
    return "\n".join(parts)


def _clean(text):
    lines = [" ".join(l.split()) for l in text.splitlines()]
    return "\n".join(l for l in lines if len(l) > 1)


def read_prescription(path):
    """Return (text, message). The text is empty when nothing could be read."""
    if not path:
        return "", "Please choose a photo or PDF first."
    try:
        ext = os.path.splitext(path)[1].lower()
        if os.path.getsize(path) > MAX_MB * 1024 * 1024:
            return "", f"The file is larger than {MAX_MB} MB. Please upload a smaller photo or PDF."
        if ext == ".pdf":
            text = _read_pdf(path)
        elif ext in IMAGE_EXT:
            from PIL import Image
            with Image.open(path) as img:
                text = _ocr_image(img)
        else:
            return "", "Please upload a JPG, PNG, WEBP or PDF file."
    except Exception:
        return "", "Sorry, this file could not be read. Please try a clearer photo or type the prescription."
    finally:
        try:
            os.remove(path)                      # never keep the patient's prescription
        except OSError:
            pass
    text = _clean(text)
    if len(text) < 5:
        return "", ("No text could be read. Handwriting is often hard to read automatically. "
                    "Please type the prescription instead.")
    return text, ("Text read from your file. **Check it carefully and correct any mistakes**, "
                  "then press Explain. Handwritten prescriptions are often misread.")
