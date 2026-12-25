from io import BytesIO
import os
import shutil
import subprocess
import tempfile
import docx
import openpyxl
import pymupdf
from fastapi import HTTPException, status
from pdf2docx import Converter
from PIL import Image, ImageOps, UnidentifiedImageError
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MARGIN_PT = {"none": 0, "small": 36, "large": 72}
A4_PORTRAIT_PX = (1240, 1754)  # ~150 DPI A4
A4_LANDSCAPE_PX = (1754, 1240)


def _flatten_to_rgb(img: Image.Image) -> Image.Image:
    """Convert image to RGB, compositing any alpha/transparency onto white."""
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return img.convert("RGB")


def images_to_pdf(
    image_bytes_list: list[bytes],
    expected_format: str,
    orientation: str = "portrait",
    page_size: str = "a4",
    margin: str = "small",
) -> BytesIO:
    """Convert one or more JPG or PNG images into a single PDF."""
    if orientation not in ("portrait", "landscape"):
        raise HTTPException(status_code=400, detail="Orientation must be 'portrait' or 'landscape'.")
    if page_size not in ("a4", "fit"):
        raise HTTPException(status_code=400, detail="Page size must be 'a4' or 'fit'.")
    if margin not in MARGIN_PT:
        raise HTTPException(status_code=400, detail="Margin must be 'none', 'small', or 'large'.")

    pages: list[Image.Image] = []
    margin_px = {"none": 0, "small": 40, "large": 80}[margin]

    for raw in image_bytes_list:
        try:
            with Image.open(BytesIO(raw)) as img:
                fmt = (img.format or "").upper()
                if expected_format == "JPEG" and fmt not in ("JPEG", "JPG"):
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid image content. Only JPG/JPEG images are allowed.",
                    )
                if expected_format == "PNG" and fmt != "PNG":
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid image content. Only PNG images are allowed.",
                    )
                rgb = _flatten_to_rgb(img)
        except HTTPException:
            raise
        except (UnidentifiedImageError, Exception):
            raise HTTPException(
                status_code=400,
                detail="One of the uploaded files is corrupted or not a valid image.",
            )

        if page_size == "fit":
            if margin_px > 0:
                canvas = Image.new(
                    "RGB",
                    (rgb.width + 2 * margin_px, rgb.height + 2 * margin_px),
                    (255, 255, 255),
                )
                canvas.paste(rgb, (margin_px, margin_px))
                pages.append(canvas)
            else:
                pages.append(rgb)
        else:
            canvas_size = A4_PORTRAIT_PX if orientation == "portrait" else A4_LANDSCAPE_PX
            canvas = Image.new("RGB", canvas_size, (255, 255, 255))
            avail_w = max(1, canvas_size[0] - 2 * margin_px)
            avail_h = max(1, canvas_size[1] - 2 * margin_px)
            fitted = ImageOps.contain(rgb, (avail_w, avail_h), Image.Resampling.LANCZOS)
            offset_x = (canvas_size[0] - fitted.width) // 2
            offset_y = (canvas_size[1] - fitted.height) // 2
            canvas.paste(fitted, (offset_x, offset_y))
            pages.append(canvas)

    output = BytesIO()
    pages[0].save(output, format="PDF", save_all=True, append_images=pages[1:], resolution=150.0)
    output.seek(0)
    return output


def _try_libreoffice_convert(input_bytes: bytes, ext: str) -> BytesIO | None:
    """Use LibreOffice headless if installed; return None if unavailable."""
    soffice = shutil.which("soffice")
    if not soffice:
        return None
    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, f"input{ext}")
        with open(in_path, "wb") as f:
            f.write(input_bytes)
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", tmpdir, in_path],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )
        out_path = os.path.join(tmpdir, "input.pdf")
        with open(out_path, "rb") as f:
            buf = BytesIO(f.read())
        buf.seek(0)
        return buf


def docx_to_pdf(docx_bytes: bytes) -> BytesIO:
    """Convert a DOCX file to PDF."""
    try:
        doc = docx.Document(BytesIO(docx_bytes))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted DOCX document.",
        )

    lo_result = _try_libreoffice_convert(docx_bytes, ".docx")
    if lo_result is not None:
        return lo_result

    output = BytesIO()
    pdf = SimpleDocTemplate(output, pagesize=A4, leftMargin=50, rightMargin=50, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    story = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe, styles["Normal"]))
            story.append(Spacer(1, 8))

    for table in doc.tables:
        data = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        if data:
            t = Table(data, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(t)
            story.append(Spacer(1, 12))

    if not story:
        story.append(Paragraph("(Empty document)", styles["Normal"]))

    pdf.build(story)
    output.seek(0)
    return output


def xlsx_to_pdf(xlsx_bytes: bytes) -> BytesIO:
    """Convert an XLSX workbook (including multiple worksheets) to PDF."""
    try:
        wb = openpyxl.load_workbook(BytesIO(xlsx_bytes), data_only=True)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted XLSX spreadsheet.",
        )

    lo_result = _try_libreoffice_convert(xlsx_bytes, ".xlsx")
    if lo_result is not None:
        return lo_result

    output = BytesIO()
    pdf = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    styles = getSampleStyleSheet()
    story = []

    for idx, sheet_name in enumerate(wb.sheetnames):
        ws = wb[sheet_name]
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(f"<b>{sheet_name}</b>", styles["Heading2"]))
        story.append(Spacer(1, 8))

        rows = [
            ["" if cell is None else str(cell) for cell in row]
            for row in ws.iter_rows(values_only=True)
        ]
        # Trim trailing empty rows
        while rows and all(c == "" for c in rows[-1]):
            rows.pop()

        if rows:
            t = Table(rows, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(t)
        else:
            story.append(Paragraph("(Empty worksheet)", styles["Normal"]))

    pdf.build(story)
    output.seek(0)
    return output


def pdf_to_docx(pdf_bytes: bytes) -> BytesIO:
    """Convert a text-based PDF to DOCX using pdf2docx."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        has_text = any(page.get_text("text").strip() for page in doc)
    finally:
        doc.close()

    if not has_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This PDF appears to be scanned or image-only. PDFHub does not currently support OCR for scanned PDFs.",
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "input.pdf")
        docx_path = os.path.join(tmpdir, "output.docx")
        with open(pdf_path, "wb") as f:
            f.write(pdf_bytes)

        cv = Converter(pdf_path)
        try:
            cv.convert(docx_path)
        finally:
            cv.close()

        with open(docx_path, "rb") as f:
            output = BytesIO(f.read())
    output.seek(0)
    return output
