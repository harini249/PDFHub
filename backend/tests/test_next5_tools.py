import os
import urllib.error
import urllib.request
from io import BytesIO
from pypdf import PdfReader, PdfWriter

BASE_URL = os.environ.get("TEST_BASE_URL", "http://127.0.0.1:8000")


def make_pdf(num_pages: int = 4) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=200, height=200)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def post_multipart(
    path: str,
    files: list[tuple[str, str, bytes, str]],
    fields: list[tuple[str, str]] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    boundary = "----PDFHubNext5Boundary"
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
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def main() -> None:
    pdf_4 = make_pdf(4)

    # 1. Reorder PDF valid + invalid
    s, _, b = post_multipart(
        "/api/pdf/reorder",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("order", "4,2,1,3")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 4
    s, _, _ = post_multipart(
        "/api/pdf/reorder",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("order", "1,2,2,4")],
    )
    assert s == 400
    print("1. Reorder PDF -> 200 (valid), 400 (duplicate page)")

    # 2. Rotate PDF valid + invalid angle
    s, _, b = post_multipart(
        "/api/pdf/rotate",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("angle", "90"), ("rotate_all", "true")],
    )
    assert s == 200 and PdfReader(BytesIO(b)).pages[0].get("/Rotate") == 90
    s, _, _ = post_multipart(
        "/api/pdf/rotate",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("angle", "45"), ("rotate_all", "true")],
    )
    assert s == 400
    print("2. Rotate PDF -> 200 (90 deg), 400 (45 deg)")

    # 3. Compress PDF
    s, _, b = post_multipart(
        "/api/pdf/compress",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("level", "recommended")],
    )
    assert s == 200 and len(PdfReader(BytesIO(b)).pages) == 4
    print(f"3. Compress PDF -> 200, {len(b)} bytes")

    # 4. Protect PDF + Unlock PDF (wrong password & right password)
    s, _, protected_bytes = post_multipart(
        "/api/pdf/protect",
        [("file", "doc.pdf", pdf_4, "application/pdf")],
        [("password", "secret123"), ("confirm_password", "secret123")],
    )
    assert s == 200 and PdfReader(BytesIO(protected_bytes)).is_encrypted
    print("4. Protect PDF -> 200, encrypted")

    s, _, _ = post_multipart(
        "/api/pdf/unlock",
        [("file", "protected.pdf", protected_bytes, "application/pdf")],
        [("password", "wrongpass")],
    )
    assert s == 400
    s, _, unlocked_bytes = post_multipart(
        "/api/pdf/unlock",
        [("file", "protected.pdf", protected_bytes, "application/pdf")],
        [("password", "secret123")],
    )
    assert s == 200 and not PdfReader(BytesIO(unlocked_bytes)).is_encrypted
    print("5. Unlock PDF -> 400 (wrong password), 200 (correct password)")

    print("ALL NEXT 5 PDF TOOLS TESTS PASSED")


if __name__ == "__main__":
    main()
