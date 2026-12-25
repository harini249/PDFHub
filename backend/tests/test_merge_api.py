import json
import urllib.error
import urllib.request
from io import BytesIO
from pypdf import PdfReader, PdfWriter

BASE_URL = "http://127.0.0.1:8000"


def make_pdf(num_pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=200, height=200)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def build_multipart(files: list[tuple[str, bytes, str]]) -> tuple[bytes, str]:
    boundary = "----PDFHubTestBoundary12345"
    lines: list[bytes] = []
    for filename, data, content_type in files:
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(
            f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'.encode()
        )
        lines.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        lines.append(data)
        lines.append(b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode())
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


def post_merge(files: list[tuple[str, bytes, str]]) -> tuple[int, dict, bytes]:
    body, content_type = build_multipart(files)
    req = urllib.request.Request(
        f"{BASE_URL}/api/pdf/merge",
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
    # 1. Health check
    with urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=5) as resp:
        assert resp.status == 200
        print("1. GET /api/health ->", resp.status, resp.read().decode())

    # 2. Swagger / OpenAPI check
    with urllib.request.urlopen(f"{BASE_URL}/openapi.json", timeout=5) as resp:
        spec = json.loads(resp.read().decode())
        assert "/api/pdf/merge" in spec["paths"]
        print("2. OpenAPI contains /api/pdf/merge -> OK")

    # 3. Two valid PDFs (2 pages + 3 pages = 5 pages)
    pdf1 = make_pdf(2)
    pdf2 = make_pdf(3)
    status_code, headers, body = post_merge([
        ("first.pdf", pdf1, "application/pdf"),
        ("second.pdf", pdf2, "application/pdf"),
    ])
    assert status_code == 200, f"Expected 200, got {status_code}: {body}"
    assert "application/pdf" in headers.get("content-type", "")
    assert "merged.pdf" in headers.get("content-disposition", "")
    merged_reader = PdfReader(BytesIO(body))
    assert len(merged_reader.pages) == 5, f"Expected 5 pages, got {len(merged_reader.pages)}"
    print(f"3. Two valid PDFs -> {status_code}, merged.pdf has {len(merged_reader.pages)} pages")

    # 4. Single PDF
    status_code, _, body = post_merge([("only.pdf", pdf1, "application/pdf")])
    assert status_code == 400
    print(f"4. One PDF -> {status_code} {body.decode()}")

    # 5. Non-PDF (JPG/PNG)
    status_code, _, body = post_merge([
        ("first.pdf", pdf1, "application/pdf"),
        ("image.png", b"\x89PNG\r\n\x1a\nfake", "image/png"),
    ])
    assert status_code == 400
    print(f"5. PNG file -> {status_code} {body.decode()}")

    # 6. Corrupted PDF
    status_code, _, body = post_merge([
        ("first.pdf", pdf1, "application/pdf"),
        ("corrupt.pdf", b"%PDF-1.4\ncorrupted-content", "application/pdf"),
    ])
    assert status_code == 400
    print(f"6. Corrupted PDF -> {status_code} {body.decode()}")

    print("ALL BACKEND MERGE TESTS PASSED")


if __name__ == "__main__":
    main()
