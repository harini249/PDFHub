from io import BytesIO
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_FILE_SIZE_MB = 25
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


async def validate_and_read_pdfs(files: list[UploadFile]) -> list[bytes]:
    """Validate uploaded PDF files and return their raw bytes."""
    if len(files) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least two PDF files are required to merge.",
        )

    pdf_bytes_list: list[bytes] = []

    for upload in files:
        filename = upload.filename or "unnamed"
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file extension for '{filename}'. Only PDF files are allowed.",
            )

        content = await upload.read()

        if len(content) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{filename}' is empty.",
            )

        if len(content) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{filename}' exceeds the {MAX_FILE_SIZE_MB} MB size limit.",
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{filename}' is not a valid PDF document.",
            )

        try:
            reader = PdfReader(BytesIO(content))
            if len(reader.pages) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File '{filename}' contains no pages.",
                )
        except HTTPException:
            raise
        except (PdfReadError, Exception):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{filename}' is corrupted or cannot be read as a PDF.",
            )

        pdf_bytes_list.append(content)

    return pdf_bytes_list


async def validate_and_read_single_pdf(upload: UploadFile) -> tuple[bytes, int]:
    """Validate a single uploaded PDF file and return (bytes, total_pages)."""
    filename = upload.filename or "unnamed"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file extension for '{filename}'. Only PDF files are allowed.",
        )

    content = await upload.read()

    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' is empty.",
        )

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File '{filename}' exceeds the {MAX_FILE_SIZE_MB} MB size limit.",
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' is not a valid PDF document.",
        )

    try:
        reader = PdfReader(BytesIO(content))
        total_pages = len(reader.pages)
        if total_pages == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{filename}' contains no pages.",
            )
    except HTTPException:
        raise
    except (PdfReadError, Exception):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' is corrupted or cannot be read as a PDF.",
        )

    return content, total_pages


def parse_split_ranges(ranges_str: str, total_pages: int) -> list[tuple[int, int]]:
    """Parse comma-separated page ranges (e.g. '1-3, 4-6') into (start, end) 1-indexed tuples."""
    cleaned = ranges_str.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least one page range (e.g. 1-3, 4-6).",
        )

    parsed: list[tuple[int, int]] = []
    for part in cleaned.split(","):
        token = part.strip()
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid empty range in input.",
            )
        if "-" in token:
            pieces = token.split("-")
            if len(pieces) != 2 or not pieces[0].strip().isdigit() or not pieces[1].strip().isdigit():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid page range '{token}'. Use format like 1-3.",
                )
            start, end = int(pieces[0].strip()), int(pieces[1].strip())
        elif token.isdigit():
            start = end = int(token)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid page range '{token}'.",
            )

        if start < 1 or end > total_pages or start > end:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Page range '{token}' is out of bounds for a {total_pages}-page PDF.",
            )
        parsed.append((start, end))

    return parsed


def parse_page_selection(pages_str: str, total_pages: int) -> list[int]:
    """Parse comma-separated pages/ranges (e.g. '1, 3, 5-7') into 1-indexed page numbers."""
    cleaned = pages_str.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please specify at least one page or range (e.g. 1, 3, 5-7).",
        )

    pages: list[int] = []
    for part in cleaned.split(","):
        token = part.strip()
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid empty page token in input.",
            )
        if "-" in token:
            pieces = token.split("-")
            if len(pieces) != 2 or not pieces[0].strip().isdigit() or not pieces[1].strip().isdigit():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid page range '{token}'. Use format like 5-7.",
                )
            start, end = int(pieces[0].strip()), int(pieces[1].strip())
            if start < 1 or end > total_pages or start > end:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Page range '{token}' is out of bounds for a {total_pages}-page PDF.",
                )
            pages.extend(range(start, end + 1))
        elif token.isdigit():
            page_num = int(token)
            if page_num < 1 or page_num > total_pages:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Page {page_num} is out of bounds for a {total_pages}-page PDF.",
                )
            pages.append(page_num)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid page value '{token}'.",
            )

    return pages


def parse_reorder_pages(order_str: str, total_pages: int) -> list[int]:
    """Validate that every page 1..total_pages appears exactly once in order_str."""
    cleaned = order_str.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a page order (e.g. 3,1,2,4).",
        )

    parts = [p.strip() for p in cleaned.split(",")]
    if any(not p.isdigit() for p in parts):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page order must be a comma-separated list of page numbers (e.g. 3,1,2,4).",
        )

    order = [int(p) for p in parts]
    expected = set(range(1, total_pages + 1))
    if len(order) != total_pages or set(order) != expected:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Page order must include every page from 1 to {total_pages} exactly once.",
        )

    return order


def validate_rotation_angle(angle: int) -> int:
    """Validate clockwise rotation angle is 90, 180, or 270."""
    if angle not in (90, 180, 270):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rotation angle must be 90, 180, or 270 degrees.",
        )
    return angle


async def validate_and_read_encrypted_pdf(upload: UploadFile) -> bytes:
    """Validate an uploaded PDF for unlocking (allows encrypted PDFs)."""
    filename = upload.filename or "unnamed"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file extension for '{filename}'. Only PDF files are allowed.",
        )

    content = await upload.read()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' is empty.",
        )
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File '{filename}' exceeds the {MAX_FILE_SIZE_MB} MB size limit.",
        )
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{filename}' is not a valid PDF document.",
        )
    return content
