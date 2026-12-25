from io import BytesIO
from pypdf import PdfReader, PdfWriter


def merge_pdfs(pdf_bytes_list: list[bytes]) -> BytesIO:
    """Merge multiple PDF byte payloads in order and return an in-memory BytesIO stream."""
    writer = PdfWriter()

    for pdf_bytes in pdf_bytes_list:
        reader = PdfReader(BytesIO(pdf_bytes))
        for page in reader.pages:
            writer.add_page(page)

    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output
