from io import BytesIO
import zipfile
import pymupdf
from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError


def _hex_to_rgb_float(color_hex: str) -> tuple[float, float, float]:
    cleaned = color_hex.lstrip("#")
    if len(cleaned) != 6:
        raise HTTPException(status_code=400, detail="Color must be a 6-digit hex code (e.g. #DC2626).")
    try:
        r = int(cleaned[0:2], 16) / 255.0
        g = int(cleaned[2:4], 16) / 255.0
        b = int(cleaned[4:6], 16) / 255.0
        return (r, g, b)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid hex color value.")


def _compute_point(rect: pymupdf.Rect, position: str, margin: float = 40.0) -> pymupdf.Point:
    w, h = rect.width, rect.height
    positions = {
        "top-left": pymupdf.Point(margin, margin + 14),
        "top-center": pymupdf.Point(w / 2 - 40, margin + 14),
        "top-right": pymupdf.Point(max(margin, w - margin - 80), margin + 14),
        "center": pymupdf.Point(w / 2 - 40, h / 2),
        "bottom-left": pymupdf.Point(margin, max(margin, h - margin)),
        "bottom-center": pymupdf.Point(w / 2 - 40, max(margin, h - margin)),
        "bottom-right": pymupdf.Point(max(margin, w - margin - 80), max(margin, h - margin)),
    }
    if position not in positions:
        raise HTTPException(status_code=400, detail=f"Invalid position '{position}'.")
    return positions[position]


def pdf_to_jpg_zip(pdf_bytes: bytes, pages: list[int] | None, dpi: int = 150) -> BytesIO:
    if dpi not in (72, 150, 300):
        raise HTTPException(status_code=400, detail="DPI must be 72, 150, or 300.")

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    zip_buffer = BytesIO()
    try:
        target_pages = pages if pages is not None else list(range(1, len(doc) + 1))
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for p_num in target_pages:
                page = doc[p_num - 1]
                pix = page.get_pixmap(dpi=dpi)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                img_buf = BytesIO()
                img.save(img_buf, format="JPEG", quality=90)
                zf.writestr(f"page_{p_num}.jpg", img_buf.getvalue())
    finally:
        doc.close()

    zip_buffer.seek(0)
    return zip_buffer


def add_text_to_pdf(
    pdf_bytes: bytes,
    page_num: int,
    text: str,
    font_size: int = 16,
    color_hex: str = "#111827",
    position: str = "top-left",
) -> BytesIO:
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text content cannot be empty.")
    if not (6 <= font_size <= 96):
        raise HTTPException(status_code=400, detail="Font size must be between 6 and 96.")

    color = _hex_to_rgb_float(color_hex)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_num < 1 or page_num > len(doc):
            raise HTTPException(
                status_code=400,
                detail=f"Page {page_num} is out of bounds for a {len(doc)}-page PDF.",
            )
        page = doc[page_num - 1]
        pt = _compute_point(page.rect, position)
        page.insert_text(pt, text, fontsize=font_size, color=color)
        out = BytesIO(doc.tobytes())
    finally:
        doc.close()
    out.seek(0)
    return out


def add_image_to_pdf(
    pdf_bytes: bytes,
    image_bytes: bytes,
    page_num: int,
    position: str = "center",
    width_percent: int = 35,
) -> BytesIO:
    if not (5 <= width_percent <= 100):
        raise HTTPException(status_code=400, detail="Image width percentage must be between 5 and 100.")

    try:
        with Image.open(BytesIO(image_bytes)) as img:
            img_w, img_h = img.size
            if img_w <= 0 or img_h <= 0:
                raise HTTPException(status_code=400, detail="Invalid image dimensions.")
    except HTTPException:
        raise
    except (UnidentifiedImageError, Exception):
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file.")

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_num < 1 or page_num > len(doc):
            raise HTTPException(
                status_code=400,
                detail=f"Page {page_num} is out of bounds for a {len(doc)}-page PDF.",
            )
        page = doc[page_num - 1]
        pw, ph = page.rect.width, page.rect.height
        target_w = pw * (width_percent / 100.0)
        target_h = target_w * (img_h / img_w)
        margin = 36.0

        coords = {
            "top-left": (margin, margin),
            "top-right": (max(margin, pw - target_w - margin), margin),
            "center": ((pw - target_w) / 2, (ph - target_h) / 2),
            "bottom-left": (margin, max(margin, ph - target_h - margin)),
            "bottom-right": (max(margin, pw - target_w - margin), max(margin, ph - target_h - margin)),
        }
        if position not in coords:
            raise HTTPException(status_code=400, detail=f"Invalid image position '{position}'.")
        x0, y0 = coords[position]
        rect = pymupdf.Rect(x0, y0, x0 + target_w, y0 + target_h)
        page.insert_image(rect, stream=image_bytes)
        out = BytesIO(doc.tobytes())
    finally:
        doc.close()
    out.seek(0)
    return out


def add_page_numbers_to_pdf(
    pdf_bytes: bytes,
    position: str = "bottom-center",
    font_size: int = 12,
    start_number: int = 1,
    exclude_first: bool = False,
) -> BytesIO:
    if not (6 <= font_size <= 48):
        raise HTTPException(status_code=400, detail="Font size must be between 6 and 48.")
    if start_number < 1:
        raise HTTPException(status_code=400, detail="Starting number must be at least 1.")

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        current_num = start_number
        for idx, page in enumerate(doc):
            if exclude_first and idx == 0:
                continue
            pt = _compute_point(page.rect, position, margin=28.0)
            page.insert_text(pt, str(current_num), fontsize=font_size, color=(0.15, 0.15, 0.15))
            current_num += 1
        out = BytesIO(doc.tobytes())
    finally:
        doc.close()
    out.seek(0)
    return out


def add_watermark_to_pdf(
    pdf_bytes: bytes,
    text: str,
    font_size: int = 42,
    color_hex: str = "#DC2626",
    opacity: float = 0.25,
    angle_mode: str = "diagonal",
    pages: list[int] | None = None,
) -> BytesIO:
    if not text.strip():
        raise HTTPException(status_code=400, detail="Watermark text cannot be empty.")
    if not (12 <= font_size <= 120):
        raise HTTPException(status_code=400, detail="Font size must be between 12 and 120.")
    if not (0.05 <= opacity <= 1.0):
        raise HTTPException(status_code=400, detail="Opacity must be between 0.05 and 1.0.")
    if angle_mode not in ("diagonal", "horizontal"):
        raise HTTPException(status_code=400, detail="Angle mode must be 'diagonal' or 'horizontal'.")

    color = _hex_to_rgb_float(color_hex)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        target_set = set(pages) if pages is not None else None
        for idx, page in enumerate(doc, start=1):
            if target_set is not None and idx not in target_set:
                continue
            rect = page.rect
            pt = pymupdf.Point(rect.width * 0.22, rect.height * 0.55)
            tw = pymupdf.TextWriter(rect)
            tw.append(pt, text, fontsize=font_size)
            morph = (pt, pymupdf.Matrix(45)) if angle_mode == "diagonal" else None
            tw.write_text(page, color=color, opacity=opacity, morph=morph)
        out = BytesIO(doc.tobytes())
    finally:
        doc.close()
    out.seek(0)
    return out
