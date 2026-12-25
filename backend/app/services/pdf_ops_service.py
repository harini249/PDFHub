from io import BytesIO
import zipfile
import pymupdf as fitz
from fastapi import HTTPException, status
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError


def split_pdf_to_zip(pdf_bytes: bytes, ranges: list[tuple[int, int]]) -> BytesIO:
    """Split a PDF into multiple PDFs by 1-indexed (start, end) ranges and return a ZIP stream."""
    reader = PdfReader(BytesIO(pdf_bytes))
    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, (start, end) in enumerate(ranges, start=1):
            writer = PdfWriter()
            for page_num in range(start, end + 1):
                writer.add_page(reader.pages[page_num - 1])
            part_buffer = BytesIO()
            writer.write(part_buffer)
            zf.writestr(f"split_{idx}_pages_{start}-{end}.pdf", part_buffer.getvalue())

    zip_buffer.seek(0)
    return zip_buffer


def extract_pdf_pages(pdf_bytes: bytes, pages: list[int]) -> BytesIO:
    """Extract selected 1-indexed pages in the exact selected order."""
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()

    for page_num in pages:
        writer.add_page(reader.pages[page_num - 1])

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def reorder_pdf(pdf_bytes: bytes, order: list[int]) -> BytesIO:
    """Reorder PDF pages according to 1-indexed order list."""
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page_num in order:
        writer.add_page(reader.pages[page_num - 1])
    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def rotate_pdf(pdf_bytes: bytes, pages: list[int] | None, angle: int) -> BytesIO:
    """Rotate specified 1-indexed pages (or all pages if pages is None) clockwise."""
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    target_set = set(pages) if pages is not None else None

    for idx, page in enumerate(reader.pages, start=1):
        if target_set is None or idx in target_set:
            page.rotate(angle)
        writer.add_page(page)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def compress_pdf(pdf_bytes: bytes, level: str) -> BytesIO:
    """Compress a PDF using PyMuPDF optimization levels: low, recommended, high."""
    if level not in ("low", "recommended", "high"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Compression level must be 'low', 'recommended', or 'high'.",
        )

    garbage_map = {"low": 1, "recommended": 3, "high": 4}
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if level == "high":
            doc.rewrite_images(dpi_threshold=150, dpi_target=100, quality=65)
        output_bytes = doc.tobytes(
            garbage=garbage_map[level],
            deflate=True,
            clean=level in ("recommended", "high"),
        )
    finally:
        doc.close()

    output = BytesIO(output_bytes)
    output.seek(0)
    return output


def protect_pdf(pdf_bytes: bytes, password: str) -> BytesIO:
    """Encrypt a PDF with the provided password."""
    reader = PdfReader(BytesIO(pdf_bytes))
    if reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This PDF is already password-protected.",
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def unlock_pdf(pdf_bytes: bytes, password: str) -> BytesIO:
    """Decrypt a password-protected PDF after verifying the password."""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
    except (PdfReadError, Exception):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is corrupted or cannot be read as a PDF.",
        )

    if not reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This PDF is not password-protected.",
        )

    result = reader.decrypt(password)
    if result == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect password. Unable to unlock the PDF.",
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def remove_pdf_pages(pdf_bytes: bytes, pages_to_remove: list[int]) -> BytesIO:
    """Remove selected 1-indexed pages and keep remaining pages in original order."""
    reader = PdfReader(BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    remove_set = set(pages_to_remove)

    if len(remove_set) >= total_pages:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove all pages from the PDF.",
        )

    writer = PdfWriter()
    for page_num in range(1, total_pages + 1):
        if page_num not in remove_set:
            writer.add_page(reader.pages[page_num - 1])

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def reorder_pdf(pdf_bytes: bytes, order: list[int]) -> BytesIO:
    """Reorder PDF pages according to 1-indexed order list."""
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page_num in order:
        writer.add_page(reader.pages[page_num - 1])
    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def rotate_pdf(pdf_bytes: bytes, pages: list[int] | None, angle: int) -> BytesIO:
    """Rotate specified 1-indexed pages (or all pages if pages is None) clockwise."""
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    target_set = set(pages) if pages is not None else None

    for idx, page in enumerate(reader.pages, start=1):
        if target_set is None or idx in target_set:
            page.rotate(angle)
        writer.add_page(page)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def compress_pdf(pdf_bytes: bytes, level: str) -> BytesIO:
    """Compress a PDF using PyMuPDF optimization levels: low, recommended, high."""
    if level not in ("low", "recommended", "high"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Compression level must be 'low', 'recommended', or 'high'.",
        )

    garbage_map = {"low": 1, "recommended": 3, "high": 4}
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if level == "high":
            doc.rewrite_images(dpi_threshold=150, dpi_target=100, quality=65)
        output_bytes = doc.tobytes(
            garbage=garbage_map[level],
            deflate=True,
            clean=level in ("recommended", "high"),
        )
    finally:
        doc.close()

    output = BytesIO(output_bytes)
    output.seek(0)
    return output


def protect_pdf(pdf_bytes: bytes, password: str) -> BytesIO:
    """Encrypt a PDF with the provided password."""
    reader = PdfReader(BytesIO(pdf_bytes))
    if reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This PDF is already password-protected.",
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


def unlock_pdf(pdf_bytes: bytes, password: str) -> BytesIO:
    """Decrypt a password-protected PDF after verifying the password."""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
    except (PdfReadError, Exception):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is corrupted or cannot be read as a PDF.",
        )

    if not reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This PDF is not password-protected.",
        )

    result = reader.decrypt(password)
    if result == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect password. Unable to unlock the PDF.",
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output
