import json
import os
import urllib.error
import urllib.request
import zipfile
from io import BytesIO
from pypdf import PdfReader, PdfWriter

BASE_URL = os.environ.get("TEST_BASE_URL", "http://127.0.0.1:8000")


def make_pdf(num_pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=200, height=200)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def build_multipart(
    files: list[tuple[str, str, bytes, str]],
    fields: list[tuple[str, str]] | None = None,
) -> tuple[bytes, str]:
    boundary = "----PDFHubToolsBoundary98765"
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
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


def post_multipart(
    path: str,
    files: list[tuple[str, str, bytes, str]],
    fields: list[tuple[str, str]] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    body, content_type = build_multipart(files, fields)
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=body,
        headers={"Content-Type": content_type},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def main() -> None:
    pdf_6 = make_pdf(6)
    pdf_2 = make_pdf(2)

    # 1. Info endpoint
    s, _, b = post_multipart("/api/pdf/info", [("file", "sample.pdf", pdf_6, "application/pdf")])
    assert s == 200 and json.loads(b.decode())["total_pages"] == 6
    print("1. POST /api/pdf/info -> 200, 6 pages")

    # 2. Merge PDF still works
    s, h, b = post_multipart(
        "/api/pdf/merge",
        [
            ("files", "a.pdf", pdf_6, "application/pdf"),
            ("files", "b.pdf", pdf_2, "application/pdf"),
        ],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 8
    print("2. POST /api/pdf/merge -> 200, 8 pages")

    # 3. Split PDF valid (including last page 6)
    s, h, b = post_multipart(
        "/api/pdf/split",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("ranges", "1-2, 3-4, 5-6")],
    )
    assert s == 200 and "application/zip" in h.get("content-type", "")
    with zipfile.ZipFile(BytesIO(b), "r") as zf:
        names = zf.namelist()
        assert len(names) == 3
        for name in names:
            assert len(PdfReader(BytesIO(zf.read(name))).pages) == 2
    print("3. POST /api/pdf/split (1-2, 3-4, 5-6) -> 200, 3 PDFs in ZIP")

    # 4. Split PDF invalid range & empty range
    s, _, _ = post_multipart(
        "/api/pdf/split",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("ranges", "1-10")],
    )
    assert s == 400
    s, _, _ = post_multipart(
        "/api/pdf/split",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("ranges", "   ")],
    )
    assert s == 400
    print("4. POST /api/pdf/split invalid/empty ranges -> 400")

    # 5. Extract Pages valid (including last page 6)
    s, h, b = post_multipart(
        "/api/pdf/extract",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("pages", "1, 3, 5-6")],
    )
    assert s == 200 and "extracted_pages.pdf" in h.get("content-disposition", "")
    assert len(PdfReader(BytesIO(b)).pages) == 4
    print("5. POST /api/pdf/extract (1, 3, 5-6) -> 200, 4 pages")

    # 6. Extract Pages invalid file
    s, _, _ = post_multipart(
        "/api/pdf/extract",
        [("file", "bad.png", b"\x89PNG\r\n", "image/png")],
        [("pages", "1")],
    )
    assert s == 400
    print("6. POST /api/pdf/extract invalid file -> 400")

    # 7. Remove Pages valid
    s, h, b = post_multipart(
        "/api/pdf/remove",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("pages", "2, 4-5")],
    )
    assert s == 200 and "pages_removed.pdf" in h.get("content-disposition", "")
    assert len(PdfReader(BytesIO(b)).pages) == 3
    print("7. POST /api/pdf/remove (2, 4-5) -> 200, 3 pages remaining")

    # 8. Remove all pages prevented
    s, _, b = post_multipart(
        "/api/pdf/remove",
        [("file", "sample.pdf", pdf_6, "application/pdf")],
        [("pages", "1-6")],
    )
    assert s == 400
    print("8. POST /api/pdf/remove all pages -> 400", b.decode())

    print("ALL 3 NEW TOOLS + MERGE TESTS PASSED")


if __name__ == "__main__":
    main()
