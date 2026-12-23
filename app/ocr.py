"""Read a prescription from a photo or PDF (M3 upload).

The text is only a draft: the patient checks and corrects it before anything is explained.
Nothing is stored. The uploaded file is deleted as soon as it has been read.

Needs: apt install tesseract-ocr tesseract-ocr-hin ; pip install pytesseract pymupdf pillow
"""
import io
import logging
import os
import re
import time
import zipfile

log = logging.getLogger("ocr")
SARVAM_KEY = os.getenv("SARVAM_API_KEY", "")
SARVAM_URL = "https://api.sarvam.ai/doc-ai/v1/job"

MAX_MB = 10
MAX_PAGES = 3
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
LANGS = os.getenv("OCR_LANGS", "eng+hin")
MIN_CONF = 70          # average word confidence (0-100) needed to trust the text.
MIN_GOOD = 0.7         # share of words read with confidence >= 60.
# Typed prescriptions score about 95; handwriting about 40, so it is refused instead of shown as gibberish.


def _ocr_image(img):
    import pytesseract
    from PIL import ImageOps

    img = ImageOps.exif_transpose(img)          # phone photos are often stored sideways
    img = img.convert("L")                       # grey
    if max(img.size) > 2400:                     # big phone photos: shrink, it is faster and reads as well
        k = 2400 / max(img.size)
        img = img.resize((int(img.width * k), int(img.height * k)))
    if max(img.size) < 1600:                     # small photos read better when enlarged
        k = 1600 / max(img.size)
        img = img.resize((int(img.width * k), int(img.height * k)))
    img = ImageOps.autocontrast(img)
    d = pytesseract.image_to_data(img, lang=LANGS, config="--psm 6", output_type=pytesseract.Output.DICT)
    lines, confs = {}, []
    for i, word in enumerate(d["text"]):
        conf = float(d["conf"][i])
        if not word.strip() or conf < 0:
            continue
        confs.append(conf)
        key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        lines.setdefault(key, []).append(word)
    text = "\n".join(" ".join(w) for _, w in sorted(lines.items()))
    return text, confs


def _read_pdf(path):
    import pymupdf as fitz
    from PIL import Image

    parts, confs = [], []
    with fitz.open(path) as doc:
        for page in list(doc)[:MAX_PAGES]:
            text = page.get_text().strip()
            if len(text) >= 20:                  # a typed PDF: take its text directly
                parts.append(text)
            else:                                # a scanned PDF: read the page as a picture
                pix = page.get_pixmap(dpi=200)
                img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                t, c = _ocr_image(img)
                parts.append(t)
                confs += c
    return "\n".join(parts), confs


def _clean(text):
    lines = [" ".join(l.split()) for l in text.splitlines()]
    return "\n".join(l for l in lines if len(l) > 1)


def sarvam_enabled():
    return bool(SARVAM_KEY)


def _small_jpeg(path, max_side=2000, quality=85):
    """Photos are sent as a JPEG at most 2000 px on the long side: a 4 MB phone photo becomes ~300 KB."""
    from PIL import Image, ImageOps
    out = os.path.splitext(path)[0] + "_small.jpg"
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((max_side, max_side))
        im.save(out, "JPEG", quality=quality, optimize=True)
    return out


def _read_sarvam(path, timeout_s=60):
    """Send one file to Sarvam Document AI (Parse) and return its text. Raises on failure."""
    if not path.lower().endswith(".pdf"):
        small = _small_jpeg(path)
        try:
            return _send_sarvam(small, timeout_s)
        finally:
            os.remove(small)
    return _send_sarvam(path, timeout_s)


def _send_sarvam(path, timeout_s):
    import httpx

    head = {"api-subscription-key": SARVAM_KEY}
    t0 = time.time()
    with httpx.Client(timeout=20) as c:
        with open(path, "rb") as f:
            r = c.post(f"{SARVAM_URL}/parse", headers=head,
                       files={"file": (os.path.basename(path), f)},
                       data={"language": "en-IN", "output_format": "md"})
        r.raise_for_status()
        job = r.json()["job_id"]
        log.warning("Sarvam: sent %d KB, job %s (%.1fs)", os.path.getsize(path) // 1024, job, time.time() - t0)
        end = time.time() + timeout_s
        while True:
            st = c.get(f"{SARVAM_URL}/{job}/status", headers=head).json().get("status")
            if st in ("completed", "partially_completed"):
                break
            if st in ("failed", "rejected") or time.time() > end:
                raise RuntimeError(f"Sarvam job {job} ended as {st}")
            time.sleep(2)
        log.warning("Sarvam: job done (%.1fs)", time.time() - t0)
        url = c.get(f"{SARVAM_URL}/{job}/download-url", headers=head).json()["url"]
        z = zipfile.ZipFile(io.BytesIO(c.get(url).content))
    log.warning("Sarvam: text downloaded (%.1fs total)", time.time() - t0)
    md = "\n".join(z.read(n).decode("utf-8", "ignore") for n in sorted(z.namelist()) if n.endswith(".md"))
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)          # drop image links
    md = re.sub(r"<[^>]+>", " ", md)                          # drop html tags
    md = re.sub(r"^[#>*\-\s|]+|[*_`|]+", "", md, flags=re.M)  # drop markdown marks
    return md


SARVAM_OK_MSG = ("Text read from your file by Sarvam AI. **Check it carefully and correct any mistakes**, "
                 "then press Explain. Handwriting can still be misread.")
HANDWRITTEN_MSG = ("This looks handwritten or unclear, so it could not be read reliably. "
                   "Please **type the prescription** in the box below.")


def read_prescription(path, allow_cloud=False):
    """Return (text, message). The text is empty when nothing could be read.

    Tesseract on this server is tried first. Only if it is not confident, and only when the patient
    ticked consent (allow_cloud) and a SARVAM_API_KEY is set, the file is sent to Sarvam AI."""
    if not path:
        return "", "Choose a photo or PDF above, then tap **Read from photo / PDF**."
    t0 = time.time()
    try:
        ext = os.path.splitext(path)[1].lower()
        if os.path.getsize(path) > MAX_MB * 1024 * 1024:
            return "", f"The file is larger than {MAX_MB} MB. Please upload a smaller photo or PDF."
        if ext == ".pdf":
            text, confs = _read_pdf(path)
        elif ext in IMAGE_EXT:
            from PIL import Image
            with Image.open(path) as img:
                text, confs = _ocr_image(img)
        else:
            return "", "Please upload a JPG, PNG, WEBP or PDF file."
        log.warning("OCR: local read took %.1fs", time.time() - t0)
        unsure = bool(confs) and (sum(confs) / len(confs) < MIN_CONF
                                  or sum(c >= 60 for c in confs) / len(confs) < MIN_GOOD)
        if unsure:
            if not (allow_cloud and sarvam_enabled()):
                extra = (" Or tick the box to let Sarvam AI read handwriting." if sarvam_enabled() else "")
                return "", HANDWRITTEN_MSG + extra
            try:
                text = _clean(_read_sarvam(path))
            except Exception as e:
                log.warning("Sarvam OCR failed: %s", e)
                return "", "Sorry, the handwriting reader is not available right now. Please type the prescription."
            if len(text) < 5:
                return "", HANDWRITTEN_MSG
            return text, SARVAM_OK_MSG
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
