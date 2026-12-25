from typing import List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from app.services.merge_service import merge_pdfs
from app.services.pdf_edit_service import (
    add_image_to_pdf,
    add_page_numbers_to_pdf,
    add_text_to_pdf,
    add_watermark_to_pdf,
    pdf_to_jpg_zip,
)
from app.services.pdf_ops_service import (
    compress_pdf,
    extract_pdf_pages,
    protect_pdf,
    remove_pdf_pages,
    reorder_pdf,
    rotate_pdf,
    split_pdf_to_zip,
    unlock_pdf,
)
from app.utils.file_validation import (
    parse_page_selection,
    parse_reorder_pages,
    parse_split_ranges,
    validate_and_read_encrypted_pdf,
    validate_and_read_pdfs,
    validate_and_read_single_pdf,
    validate_rotation_angle,
)

router = APIRouter(prefix="/api/pdf", tags=["PDF"])


@router.post("/info")
async def pdf_info_endpoint(file: UploadFile = File(...)) -> dict[str, int | str]:
    """Return basic metadata (filename, total_pages) for a validated PDF."""
    try:
        _, total_pages = await validate_and_read_single_pdf(file)
        return {"filename": file.filename or "document.pdf", "total_pages": total_pages}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to inspect PDF file.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/reorder")
async def reorder_pdf_endpoint(
    file: UploadFile = File(...),
    order: str = Form(...),
) -> StreamingResponse:
    """Reorder PDF pages according to the specified comma-separated page order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        parsed_order = parse_reorder_pages(order, total_pages)
        output_stream = reorder_pdf(pdf_bytes, parsed_order)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="reordered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while reordering the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/rotate")
async def rotate_pdf_endpoint(
    file: UploadFile = File(...),
    angle: int = Form(...),
    pages: Optional[str] = Form(None),
    rotate_all: bool = Form(False),
) -> StreamingResponse:
    """Rotate selected pages or all pages of a PDF clockwise by 90, 180, or 270 degrees."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        valid_angle = validate_rotation_angle(angle)
        selected_pages = (
            None
            if rotate_all
            else parse_page_selection(pages or "", total_pages)
        )
        output_stream = rotate_pdf(pdf_bytes, selected_pages, valid_angle)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="rotated.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while rotating the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/compress")
async def compress_pdf_endpoint(
    file: UploadFile = File(...),
    level: str = Form("recommended"),
) -> StreamingResponse:
    """Compress a PDF using PyMuPDF optimization."""
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = compress_pdf(pdf_bytes, level.lower().strip())
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="compressed.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while compressing the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/protect")
async def protect_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
) -> StreamingResponse:
    """Encrypt a PDF with a user-supplied password."""
    try:
        if not password or len(password) < 4:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 4 characters long.",
            )
        if password != confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = protect_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="protected.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while protecting the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/unlock")
async def unlock_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
) -> StreamingResponse:
    """Unlock a password-protected PDF after verifying the password."""
    try:
        if not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter the PDF password.",
            )
        pdf_bytes = await validate_and_read_encrypted_pdf(file)
        output_stream = unlock_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="unlocked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while unlocking the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/merge")
async def merge_pdf_endpoint(
    files: List[UploadFile] = File(...),
) -> StreamingResponse:
    """Merge multiple uploaded PDF files into a single PDF document."""
    try:
        pdf_bytes_list = await validate_and_read_pdfs(files)
        merged_stream = merge_pdfs(pdf_bytes_list)
        return StreamingResponse(
            merged_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="merged.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while merging PDF files.",
        )
    finally:
        for upload in files:
            await upload.close()


@router.post("/split")
async def split_pdf_endpoint(
    file: UploadFile = File(...),
    ranges: str = Form(...),
) -> StreamingResponse:
    """Split a PDF into multiple PDFs by page ranges and return a ZIP archive."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        parsed_ranges = parse_split_ranges(ranges, total_pages)
        zip_stream = split_pdf_to_zip(pdf_bytes, parsed_ranges)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="split_pdfs.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while splitting the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/reorder")
async def reorder_pdf_endpoint(
    file: UploadFile = File(...),
    order: str = Form(...),
) -> StreamingResponse:
    """Reorder PDF pages according to the specified comma-separated page order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        parsed_order = parse_reorder_pages(order, total_pages)
        output_stream = reorder_pdf(pdf_bytes, parsed_order)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="reordered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while reordering the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/rotate")
async def rotate_pdf_endpoint(
    file: UploadFile = File(...),
    angle: int = Form(...),
    pages: Optional[str] = Form(None),
    rotate_all: bool = Form(False),
) -> StreamingResponse:
    """Rotate selected pages or all pages of a PDF clockwise by 90, 180, or 270 degrees."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        valid_angle = validate_rotation_angle(angle)
        selected_pages = (
            None
            if rotate_all
            else parse_page_selection(pages or "", total_pages)
        )
        output_stream = rotate_pdf(pdf_bytes, selected_pages, valid_angle)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="rotated.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while rotating the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/compress")
async def compress_pdf_endpoint(
    file: UploadFile = File(...),
    level: str = Form("recommended"),
) -> StreamingResponse:
    """Compress a PDF using PyMuPDF optimization."""
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = compress_pdf(pdf_bytes, level.lower().strip())
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="compressed.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while compressing the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/protect")
async def protect_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
) -> StreamingResponse:
    """Encrypt a PDF with a user-supplied password."""
    try:
        if not password or len(password) < 4:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 4 characters long.",
            )
        if password != confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = protect_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="protected.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while protecting the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/unlock")
async def unlock_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
) -> StreamingResponse:
    """Unlock a password-protected PDF after verifying the password."""
    try:
        if not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter the PDF password.",
            )
        pdf_bytes = await validate_and_read_encrypted_pdf(file)
        output_stream = unlock_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="unlocked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while unlocking the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/extract")
async def extract_pages_endpoint(
    file: UploadFile = File(...),
    pages: str = Form(...),
) -> StreamingResponse:
    """Extract selected pages from a PDF in the specified order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = parse_page_selection(pages, total_pages)
        output_stream = extract_pdf_pages(pdf_bytes, selected_pages)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'attachment; filename="extracted_pages.pdf"'
            },
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while extracting pages.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/reorder")
async def reorder_pdf_endpoint(
    file: UploadFile = File(...),
    order: str = Form(...),
) -> StreamingResponse:
    """Reorder PDF pages according to the specified comma-separated page order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        parsed_order = parse_reorder_pages(order, total_pages)
        output_stream = reorder_pdf(pdf_bytes, parsed_order)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="reordered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while reordering the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/rotate")
async def rotate_pdf_endpoint(
    file: UploadFile = File(...),
    angle: int = Form(...),
    pages: Optional[str] = Form(None),
    rotate_all: bool = Form(False),
) -> StreamingResponse:
    """Rotate selected pages or all pages of a PDF clockwise by 90, 180, or 270 degrees."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        valid_angle = validate_rotation_angle(angle)
        selected_pages = (
            None
            if rotate_all
            else parse_page_selection(pages or "", total_pages)
        )
        output_stream = rotate_pdf(pdf_bytes, selected_pages, valid_angle)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="rotated.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while rotating the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/compress")
async def compress_pdf_endpoint(
    file: UploadFile = File(...),
    level: str = Form("recommended"),
) -> StreamingResponse:
    """Compress a PDF using PyMuPDF optimization."""
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = compress_pdf(pdf_bytes, level.lower().strip())
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="compressed.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while compressing the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/protect")
async def protect_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
) -> StreamingResponse:
    """Encrypt a PDF with a user-supplied password."""
    try:
        if not password or len(password) < 4:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 4 characters long.",
            )
        if password != confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = protect_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="protected.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while protecting the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/unlock")
async def unlock_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
) -> StreamingResponse:
    """Unlock a password-protected PDF after verifying the password."""
    try:
        if not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter the PDF password.",
            )
        pdf_bytes = await validate_and_read_encrypted_pdf(file)
        output_stream = unlock_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="unlocked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while unlocking the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/remove")
async def remove_pages_endpoint(
    file: UploadFile = File(...),
    pages: str = Form(...),
) -> StreamingResponse:
    """Remove selected pages from a PDF and keep remaining pages in original order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        pages_to_remove = parse_page_selection(pages, total_pages)
        output_stream = remove_pdf_pages(pdf_bytes, pages_to_remove)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'attachment; filename="pages_removed.pdf"'
            },
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while removing pages.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/reorder")
async def reorder_pdf_endpoint(
    file: UploadFile = File(...),
    order: str = Form(...),
) -> StreamingResponse:
    """Reorder PDF pages according to the specified comma-separated page order."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        parsed_order = parse_reorder_pages(order, total_pages)
        output_stream = reorder_pdf(pdf_bytes, parsed_order)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="reordered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while reordering the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/rotate")
async def rotate_pdf_endpoint(
    file: UploadFile = File(...),
    angle: int = Form(...),
    pages: Optional[str] = Form(None),
    rotate_all: bool = Form(False),
) -> StreamingResponse:
    """Rotate selected pages or all pages of a PDF clockwise by 90, 180, or 270 degrees."""
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        valid_angle = validate_rotation_angle(angle)
        selected_pages = (
            None
            if rotate_all
            else parse_page_selection(pages or "", total_pages)
        )
        output_stream = rotate_pdf(pdf_bytes, selected_pages, valid_angle)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="rotated.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while rotating the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/compress")
async def compress_pdf_endpoint(
    file: UploadFile = File(...),
    level: str = Form("recommended"),
) -> StreamingResponse:
    """Compress a PDF using PyMuPDF optimization."""
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = compress_pdf(pdf_bytes, level.lower().strip())
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="compressed.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while compressing the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/protect")
async def protect_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
) -> StreamingResponse:
    """Encrypt a PDF with a user-supplied password."""
    try:
        if not password or len(password) < 4:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 4 characters long.",
            )
        if password != confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        output_stream = protect_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="protected.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while protecting the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()


@router.post("/unlock")
async def unlock_pdf_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
) -> StreamingResponse:
    """Unlock a password-protected PDF after verifying the password."""
    try:
        if not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter the PDF password.",
            )
        pdf_bytes = await validate_and_read_encrypted_pdf(file)
        output_stream = unlock_pdf(pdf_bytes, password)
        return StreamingResponse(
            output_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="unlocked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while unlocking the PDF.",
        )
    finally:
        await file.close()


@router.post("/to-jpg")
async def pdf_to_jpg_endpoint(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    dpi: int = Form(150),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        zip_stream = pdf_to_jpg_zip(pdf_bytes, selected_pages, dpi)
        return StreamingResponse(
            zip_stream,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_jpg.zip"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to JPG.",
        )
    finally:
        await file.close()


@router.post("/add-text")
async def add_text_endpoint(
    file: UploadFile = File(...),
    page_number: int = Form(1),
    text: str = Form(...),
    font_size: int = Form(16),
    color: str = Form("#111827"),
    position: str = Form("top-left"),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_text_to_pdf(pdf_bytes, page_number, text, font_size, color, position)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="text_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding text to the PDF.",
        )
    finally:
        await file.close()


@router.post("/add-image")
async def add_image_endpoint(
    file: UploadFile = File(...),
    image: UploadFile = File(...),
    page_number: int = Form(1),
    position: str = Form("center"),
    width_percent: int = Form(35),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        img_name = (image.filename or "").lower()
        if not img_name.endswith((".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Only JPG or PNG images are allowed.")
        image_bytes = await image.read()
        if len(image_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image is empty.")
        out = add_image_to_pdf(pdf_bytes, image_bytes, page_number, position, width_percent)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="image_added.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding the image to the PDF.",
        )
    finally:
        await file.close()
        await image.close()


@router.post("/add-page-numbers")
async def add_page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    font_size: int = Form(12),
    start_number: int = Form(1),
    exclude_first: bool = Form(False),
) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        out = add_page_numbers_to_pdf(pdf_bytes, position, font_size, start_number, exclude_first)
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="numbered.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding page numbers.",
        )
    finally:
        await file.close()


@router.post("/add-watermark")
async def add_watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    font_size: int = Form(42),
    color: str = Form("#DC2626"),
    opacity: float = Form(0.25),
    angle_mode: str = Form("diagonal"),
    pages: Optional[str] = Form(None),
) -> StreamingResponse:
    try:
        pdf_bytes, total_pages = await validate_and_read_single_pdf(file)
        selected_pages = (
            parse_page_selection(pages, total_pages)
            if pages and pages.strip()
            else None
        )
        out = add_watermark_to_pdf(
            pdf_bytes, text, font_size, color, opacity, angle_mode, selected_pages
        )
        return StreamingResponse(
            out,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="watermarked.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while adding watermark.",
        )
    finally:
        await file.close()
