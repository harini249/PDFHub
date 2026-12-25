import os
import urllib.error
import urllib.request
import zipfile
from io import BytesIO
from PIL import Image
from pypdf import PdfReader, PdfWriter

BASE_URL = os.environ.get("TEST_BASE_URL", "http://127.0.0.1:8001")


def make_pdf(num_pages: int = 3) -> bytes:
    w = PdfWriter()
    for _ in range(num_pages):
        w.add_blank_page(width=400, height=600)
    buf = BytesIO()
    w.write(buf)
    return buf.getvalue()


def make_png() -> bytes:
    img = Image.new("RGB", (80, 60), (220, 38, 38))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def post_multipart(
    path: str,
    files: list[tuple[str, str, bytes, str]],
    fields: list[tuple[str, str]] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    boundary = "----PDFHubFinal5Boundary"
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
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def main() -> None:
    pdf_3 = make_pdf(3)

    # 1. PDF to JPG
    s, h, b = post_multipart(
        "/api/pdf/to-jpg",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("pages", "1, 3"), ("dpi", "150")],
    )
    assert s == 200 and "application/zip" in h.get("content-type", "")
    with zipfile.ZipFile(BytesIO(b), "r") as zf:
        assert zf.namelist() == ["page_1.jpg", "page_3.jpg"]
    s, _, _ = post_multipart(
        "/api/pdf/to-jpg",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("pages", "99")],
    )
    assert s == 400
    print("1. PDF to JPG -> 200 (2 JPGs in ZIP), 400 (out of bounds)")

    # 2. Add Text
    s, _, b = post_multipart(
        "/api/pdf/add-text",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("page_number", "2"), ("text", "PDFHub Stamp"), ("font_size", "18"), ("color", "#DC2626"), ("position", "top-left")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 3
    s, _, _ = post_multipart(
        "/api/pdf/add-text",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("page_number", "99"), ("text", "Bad")],
    )
    assert s == 400
    print("2. Add Text -> 200 (valid), 400 (invalid page)")

    # 3. Add Image
    s, _, b = post_multipart(
        "/api/pdf/add-image",
        [("file", "doc.pdf", pdf_3, "application/pdf"), ("image", "logo.png", make_png(), "image/png")],
        [("page_number", "1"), ("position", "center"), ("width_percent", "30")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 3
    print("3. Add Image -> 200 (valid)")

    # 4. Add Page Numbers
    s, _, b = post_multipart(
        "/api/pdf/add-page-numbers",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("position", "bottom-center"), ("font_size", "12"), ("start_number", "1"), ("exclude_first", "true")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 3
    print("4. Add Page Numbers -> 200 (valid)")

    # 5. Add Watermark
    s, _, b = post_multipart(
        "/api/pdf/add-watermark",
        [("file", "doc.pdf", pdf_3, "application/pdf")],
        [("text", "CONFIDENTIAL"), ("font_size", "42"), ("color", "#DC2626"), ("opacity", "0.25"), ("angle_mode", "diagonal")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 3
    print("5. Add Watermark -> 200 (valid)")

    print("ALL FINAL 5 PDF TOOLS TESTS PASSED")


if __name__ == "__main__":
    main()
