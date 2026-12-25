from typing import List
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from app.services.convert_service import (
    docx_to_pdf,
    images_to_pdf,
    pdf_to_docx,
    xlsx_to_pdf,
)
from app.utils.file_validation import MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_MB, validate_and_read_single_pdf

router = APIRouter(prefix="/api/convert", tags=["Convert"])


async def _read_checked_files(files: List[UploadFile], allowed_exts: tuple[str, ...]) -> list[bytes]:
    if not files:
        raise HTTPException(status_code=400, detail="Please upload at least one file.")
    result: list[bytes] = []
    for upload in files:
        name = (upload.filename or "unnamed").lower()
        if not name.endswith(allowed_exts):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file extension for '{upload.filename}'. Allowed: {', '.join(allowed_exts)}.",
            )
        content = await upload.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail=f"File '{upload.filename}' is empty.")
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File '{upload.filename}' exceeds the {MAX_FILE_SIZE_MB} MB limit.",
            )
        result.append(content)
    return result


@router.post("/jpg-to-pdf")
async def jpg_to_pdf_endpoint(
    files: List[UploadFile] = File(...),
    orientation: str = Form("portrait"),
    page_size: str = Form("a4"),
    margin: str = Form("small"),
) -> StreamingResponse:
    try:
        raw_list = await _read_checked_files(files, (".jpg", ".jpeg"))
        pdf_stream = images_to_pdf(raw_list, "JPEG", orientation, page_size, margin)
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="images_to_pdf.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting JPG to PDF.",
        )
    finally:
        for f in files:
            await f.close()


@router.post("/png-to-pdf")
async def png_to_pdf_endpoint(
    files: List[UploadFile] = File(...),
    orientation: str = Form("portrait"),
    page_size: str = Form("a4"),
    margin: str = Form("small"),
) -> StreamingResponse:
    try:
        raw_list = await _read_checked_files(files, (".png",))
        pdf_stream = images_to_pdf(raw_list, "PNG", orientation, page_size, margin)
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="png_to_pdf.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PNG to PDF.",
        )
    finally:
        for f in files:
            await f.close()


@router.post("/word-to-pdf")
async def word_to_pdf_endpoint(file: UploadFile = File(...)) -> StreamingResponse:
    try:
        raw_list = await _read_checked_files([file], (".docx",))
        pdf_stream = docx_to_pdf(raw_list[0])
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="word_to_pdf.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting Word to PDF.",
        )
    finally:
        await file.close()


@router.post("/excel-to-pdf")
async def excel_to_pdf_endpoint(file: UploadFile = File(...)) -> StreamingResponse:
    try:
        raw_list = await _read_checked_files([file], (".xlsx",))
        pdf_stream = xlsx_to_pdf(raw_list[0])
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="excel_to_pdf.pdf"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting Excel to PDF.",
        )
    finally:
        await file.close()


@router.post("/pdf-to-word")
async def pdf_to_word_endpoint(file: UploadFile = File(...)) -> StreamingResponse:
    try:
        pdf_bytes, _ = await validate_and_read_single_pdf(file)
        docx_stream = pdf_to_docx(pdf_bytes)
        return StreamingResponse(
            docx_stream,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="pdf_to_word.docx"'},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while converting PDF to Word.",
        )
    finally:
        await file.close()
