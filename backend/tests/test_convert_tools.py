import os
import urllib.error
import urllib.request
from io import BytesIO
import docx
import openpyxl
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

BASE_URL = os.environ.get("TEST_BASE_URL", "http://127.0.0.1:8001")


def make_image(fmt: str, rgba: bool = False) -> bytes:
    mode = "RGBA" if rgba else "RGB"
    color = (220, 38, 38, 128) if rgba else (220, 38, 38)
    img = Image.new(mode, (120, 80), color)
    buf = BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def make_docx() -> bytes:
    d = docx.Document()
    d.add_paragraph("PDFHub Word to PDF Test")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "Col A"
    t.cell(0, 1).text = "Col B"
    t.cell(1, 0).text = "Val 1"
    t.cell(1, 1).text = "Val 2"
    buf = BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Sheet1"
    ws1.append(["Item", "Count"])
    ws1.append(["PDF", 10])
    ws2 = wb.create_sheet("Sheet2")
    ws2.append(["Second", "Worksheet"])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_text_pdf() -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(100, 750, "Hello PDFHub PDF to Word conversion test.")
    c.save()
    return buf.getvalue()


def make_blank_pdf() -> bytes:
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    buf = BytesIO()
    w.write(buf)
    return buf.getvalue()


def post_multipart(
    path: str,
    files: list[tuple[str, str, bytes, str]],
    fields: list[tuple[str, str]] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    boundary = "----PDFHubConvertBoundary"
    lines: list[bytes] = []
    for field_name, value in fields or []:
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(f'Content-Disposition: form-data; name="{field_name}"\r\n\r\n'.encode())
        lines.append(value.encode())
        lines.append(b"\r\n")
    for field_name, filename, data, content_type in files:
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode()
        )
        lines.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        lines.append(data)
        lines.append(b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode())

    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=b"".join(lines),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def main() -> None:
    jpg = make_image("JPEG")
    png_rgba = make_image("PNG", rgba=True)

    # 1. JPG to PDF (single, multiple, invalid)
    s, _, b = post_multipart("/api/convert/jpg-to-pdf", [("files", "a.jpg", jpg, "image/jpeg")])
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 1
    s, _, b = post_multipart(
        "/api/convert/jpg-to-pdf",
        [("files", "a.jpg", jpg, "image/jpeg"), ("files", "b.jpg", jpg, "image/jpeg")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 2
    s, _, _ = post_multipart("/api/convert/jpg-to-pdf", [("files", "bad.txt", b"hello", "text/plain")])
    assert s == 400
    print("1. JPG to PDF -> 200 (single & multiple), 400 (invalid)")

    # 2. PNG to PDF (transparent PNG, multiple, invalid)
    s, _, b = post_multipart("/api/convert/png-to-pdf", [("files", "a.png", png_rgba, "image/png")])
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 1
    s, _, _ = post_multipart("/api/convert/png-to-pdf", [("files", "bad.jpg", jpg, "image/jpeg")])
    assert s == 400
    print("2. PNG to PDF -> 200 (transparent PNG), 400 (invalid)")

    # 3. Word to PDF (valid DOCX with table, invalid)
    s, _, b = post_multipart(
        "/api/convert/word-to-pdf",
        [("file", "doc.docx", make_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) >= 1
    s, _, _ = post_multipart("/api/convert/word-to-pdf", [("file", "bad.docx", b"not-a-docx", "application/octet-stream")])
    assert s == 400
    print("3. Word to PDF -> 200 (DOCX+table), 400 (invalid)")

    # 4. Excel to PDF (multi-sheet XLSX, invalid)
    s, _, b = post_multipart(
        "/api/convert/excel-to-pdf",
        [("file", "book.xlsx", make_xlsx(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 2
    s, _, _ = post_multipart("/api/convert/excel-to-pdf", [("file", "bad.xlsx", b"not-xlsx", "application/octet-stream")])
    assert s == 400
    print("4. Excel to PDF -> 200 (2 worksheets -> 2 pages), 400 (invalid)")

    # 5. PDF to Word (text PDF, scanned/blank PDF, invalid)
    s, _, b = post_multipart("/api/convert/pdf-to-word", [("file", "text.pdf", make_text_pdf(), "application/pdf")])
    assert s == 200
    out_doc = docx.Document(BytesIO(b))
    assert len(out_doc.paragraphs) >= 1
    s, _, _ = post_multipart("/api/convert/pdf-to-word", [("file", "blank.pdf", make_blank_pdf(), "application/pdf")])
    assert s == 400
    s, _, _ = post_multipart("/api/convert/pdf-to-word", [("file", "bad.pdf", b"not-pdf", "application/pdf")])
    assert s == 400
    print("5. PDF to Word -> 200 (valid DOCX), 400 (scanned/blank & invalid)")

    print("ALL 5 CONVERSION TOOLS TESTS PASSED")


if __name__ == "__main__":
    main()
