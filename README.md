# PDFHub – Online PDF Toolkit

PDFHub is a full-stack web application for managing, converting, editing, and securing PDF documents. It provides 19 PDF tools through a clean, responsive React interface backed by a Python FastAPI service.

---

## Project Description

PDFHub brings everyday PDF operations into a single web toolkit. Users can upload PDF, image, Word, or Excel files from their browser, configure tool-specific options (such as page ranges, rotation angles, compression levels, watermarks, or passwords), and download the processed output directly. Uploaded files are processed in memory or short-lived temporary directories and are not permanently stored on the server.

---

## Features

All 19 tools are organized into five categories:

### Organize PDF
- **Merge PDF** — Combine multiple PDF files into one document in a user-defined order (drag-and-drop or arrow reordering).
- **Split PDF** — Split a PDF by comma-separated page ranges (e.g., `1-3, 4-6`) and download all parts as a ZIP archive.
- **Extract Pages** — Extract specific pages or ranges (e.g., `1, 3, 5-7`) while preserving the selected order.
- **Remove Pages** — Delete specific pages or ranges while keeping all remaining pages in their original order.
- **Reorder PDF** — Rearrange all pages of a PDF into a custom sequence (e.g., `3, 1, 2, 4`).
- **Rotate PDF** — Rotate selected pages or all pages clockwise by `90°`, `180°`, or `270°`.

### Optimize PDF
- **Compress PDF** — Optimize PDFs using `Low`, `Recommended`, or `High` compression levels via PyMuPDF.

### Convert PDF
- **JPG to PDF** — Convert one or more JPG/JPEG images into a single PDF with orientation (`Portrait`/`Landscape`), page size (`A4`/`Fit to Image`), and margin (`None`/`Small`/`Large`) options.
- **PNG to PDF** — Convert one or more PNG images into a PDF, compositing transparent pixels onto a white background.
- **Word to PDF** — Convert `.docx` documents (paragraphs and tables) into PDF.
- **Excel to PDF** — Convert `.xlsx` workbooks (including multiple worksheets) into PDF.
- **PDF to Word** — Convert text-based PDFs into editable `.docx` documents.
- **PDF to JPG** — Render selected or all PDF pages as JPG images (`72`, `150`, or `300` DPI) packaged in a ZIP file.

### Edit PDF
- **Add Text** — Insert custom text on a chosen page with configurable font size, color, and position.
- **Add Image** — Place a JPG or PNG image onto a target page with position and width percentage controls.
- **Add Page Numbers** — Add page numbers with configurable position, font size, starting number, and optional first-page exclusion.
- **Add Watermark** — Apply a text watermark with configurable font size, color, opacity, orientation (`Diagonal`/`Horizontal`), and page selection.

### Security
- **Protect PDF** — Encrypt a PDF with a user-supplied password.
- **Unlock PDF** — Remove password protection from an encrypted PDF after verifying the correct password.

---

## Technology Stack

### Frontend
- **React 19** & **TypeScript**
- **Vite 8** (build tool and dev server)
- **Tailwind CSS v4** (`@tailwindcss/vite`)
- **React Router DOM v7** (client-side routing)
- **Axios** (multipart `FormData` uploads with `responseType: "blob"`)
- **Lucide React** (icons)

### Backend
- **Python 3.12**
- **FastAPI** & **Uvicorn** (ASGI web framework and server)
- **python-multipart** (multipart file upload handling)
- **pypdf** (PDF merging, splitting, page extraction/removal, reordering, rotation, encryption/decryption)
- **PyMuPDF (`pymupdf`)** (PDF compression, text/image/page-number/watermark insertion, PDF-to-JPG rendering, text detection)
- **Pillow (`PIL`)** (image validation, EXIF orientation, PNG transparency compositing, image-to-PDF)
- **pdf2docx** (PDF-to-DOCX conversion)
- **python-docx**, **openpyxl**, **ReportLab** (DOCX/XLSX parsing and PDF generation fallback when LibreOffice is not installed)

---

## System Architecture

1. **Client (React + Vite)** runs on `http://localhost:5173`. Each tool page validates file extensions and size (`25 MB` max per file) on the client, builds a `FormData` payload, and sends an Axios `POST` request with `responseType: "blob"` to the backend.
2. **API Server (FastAPI + Uvicorn)** runs on `http://127.0.0.1:8000` with CORS configured for `http://localhost:5173`.
3. **Validation & Processing**:
   - `file_validation.py` verifies extensions, non-empty payloads, size limits, `%PDF-` signatures, and readability.
   - Service modules (`merge_service.py`, `pdf_ops_service.py`, `convert_service.py`, `pdf_edit_service.py`) process files in memory (`BytesIO`) or short-lived `tempfile.TemporaryDirectory()` contexts.
4. **Response**: The backend returns a `StreamingResponse` (`application/pdf`, `application/zip`, or `application/vnd.openxmlformats-officedocument.wordprocessingml.document`), which the frontend triggers as a browser download.

---

## Project Folder Structure

```text
PDFHub – Online PDF Toolkit/
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   │   ├── convert_routes.py
│   │   │   └── pdf_routes.py
│   │   ├── services/
│   │   │   ├── convert_service.py
│   │   │   ├── merge_service.py
│   │   │   ├── pdf_edit_service.py
│   │   │   └── pdf_ops_service.py
│   │   ├── utils/
│   │   │   └── file_validation.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_convert_tools.py
│   │   ├── test_final5_tools.py
│   │   ├── test_merge_api.py
│   │   ├── test_next5_tools.py
│   │   └── test_pdf_tools.py
│   └── requirements.txt
└── frontend/
    ├── public/
    ├── src/
    │   ├── components/
    │   │   ├── Footer.tsx
    │   │   ├── Hero.tsx
    │   │   ├── Navbar.tsx
    │   │   ├── PdfDropzone.tsx
    │   │   ├── SinglePdfToolPage.tsx
    │   │   ├── ToolCard.tsx
    │   │   └── ToolSection.tsx
    │   ├── data/
    │   │   └── tools.ts
    │   ├── pages/
    │   │   ├── AddImagePage.tsx
    │   │   ├── AddPageNumbersPage.tsx
    │   │   ├── AddTextPage.tsx
    │   │   ├── AddWatermarkPage.tsx
    │   │   ├── CompressPdfPage.tsx
    │   │   ├── HomePage.tsx
    │   │   ├── ImageToPdfPage.tsx
    │   │   ├── MergePdfPage.tsx
    │   │   ├── PdfToJpgPage.tsx
    │   │   ├── ProtectPdfPage.tsx
    │   │   ├── RotatePdfPage.tsx
    │   │   ├── SimpleConvertPage.tsx
    │   │   ├── ToolPlaceholderPage.tsx
    │   │   └── UnlockPdfPage.tsx
    │   ├── services/
    │   │   └── pdfApi.ts
    │   ├── App.tsx
    │   ├── index.css
    │   └── main.tsx
    ├── index.html
    ├── package.json
    └── vite.config.ts
```

---

## Prerequisites

- **Node.js** (LTS, e.g., `v26.x` or `v20+`) and **npm**
- **Python 3.12**

---

## Installation and Setup

### 1. Backend Setup (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 2. Frontend Setup (Windows PowerShell)

```powershell
cd frontend
npm install
```

> **Note:** No `.env` file is required for local development. The frontend targets `http://127.0.0.1:8000` in `frontend/src/services/pdfApi.ts`, and the backend allows `http://localhost:5173` in `backend/app/main.py`.

---

## How to Run Frontend and Backend

Open two PowerShell terminals:

**Terminal 1 — Start the FastAPI Backend:**
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- Health check: `http://127.0.0.1:8000/api/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

**Terminal 2 — Start the React Frontend:**
```powershell
cd frontend
npm run dev
```
- Application URL: `http://localhost:5173/`

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `POST` | `/api/pdf/info` | Returns PDF filename and total page count |
| `POST` | `/api/pdf/merge` | Merge multiple PDFs into `merged.pdf` |
| `POST` | `/api/pdf/split` | Split PDF by page ranges into `split_pdfs.zip` |
| `POST` | `/api/pdf/extract` | Extract selected pages into `extracted_pages.pdf` |
| `POST` | `/api/pdf/remove` | Remove selected pages into `pages_removed.pdf` |
| `POST` | `/api/pdf/reorder` | Reorder all pages into `reordered.pdf` |
| `POST` | `/api/pdf/rotate` | Rotate selected or all pages into `rotated.pdf` |
| `POST` | `/api/pdf/compress` | Compress PDF into `compressed.pdf` |
| `POST` | `/api/pdf/protect` | Encrypt PDF with password into `protected.pdf` |
| `POST` | `/api/pdf/unlock` | Decrypt PDF with password into `unlocked.pdf` |
| `POST` | `/api/pdf/to-jpg` | Render PDF pages to JPGs in `pdf_to_jpg.zip` |
| `POST` | `/api/pdf/add-text` | Insert text onto a page into `text_added.pdf` |
| `POST` | `/api/pdf/add-image` | Insert JPG/PNG onto a page into `image_added.pdf` |
| `POST` | `/api/pdf/add-page-numbers` | Add page numbers into `numbered.pdf` |
| `POST` | `/api/pdf/add-watermark` | Add text watermark into `watermarked.pdf` |
| `POST` | `/api/convert/jpg-to-pdf` | Convert JPGs to `images_to_pdf.pdf` |
| `POST` | `/api/convert/png-to-pdf` | Convert PNGs to `png_to_pdf.pdf` |
| `POST` | `/api/convert/word-to-pdf` | Convert `.docx` to `word_to_pdf.pdf` |
| `POST` | `/api/convert/excel-to-pdf` | Convert `.xlsx` to `excel_to_pdf.pdf` |
| `POST` | `/api/convert/pdf-to-word` | Convert text-based PDF to `pdf_to_word.docx` |

---

## How to Use the Application

1. Start both the backend (`:8000`) and frontend (`:5173`) servers.
2. Open `http://localhost:5173/` and select any of the 19 PDF tools from the homepage.
3. Drag and drop or browse to upload your file(s), configure any options, and click the action button.
4. The processed file downloads automatically. Single-file tools reset automatically after a successful download so you can immediately process another file; **Merge PDF** keeps your file list until you click **Clear All**.

---

## Testing

### Frontend Production Build
```powershell
cd frontend
npm run build
```

### Backend API Tests
Start the backend server (e.g., on port `8001` with `TEST_BASE_URL` set, or `8000` by default) and run the test scripts:
```powershell
cd backend
$env:TEST_BASE_URL = "http://127.0.0.1:8000"
.\.venv\Scripts\python.exe tests\test_pdf_tools.py
.\.venv\Scripts\python.exe tests\test_next5_tools.py
.\.venv\Scripts\python.exe tests\test_convert_tools.py
.\.venv\Scripts\python.exe tests\test_final5_tools.py
```
The test suites cover valid operations, invalid file types, corrupted files, out-of-bounds page ranges, invalid rotation angles, wrong passwords, and scanned/blank PDF handling.

---

## Current Limitations

- **No OCR**: `PDF to Word` requires text-based PDFs; scanned/image-only PDFs are rejected with an error message.
- **Word/Excel to PDF Fallback**: If LibreOffice (`soffice`) is not installed on the system, `Word to PDF` and `Excel to PDF` use `python-docx`/`openpyxl` with `ReportLab`, which preserves text, tables, and multiple worksheets but simplifies complex Office formatting.
- **Local Development Configuration**: API base URL (`http://127.0.0.1:8000`) and CORS origin (`http://localhost:5173`) are configured for local development.
- **File Size Limit**: Individual uploads are capped at `25 MB` per file.

---

## Future Enhancements

- Add OCR support (e.g., Tesseract) for scanned PDFs in `PDF to Word`.
- Add environment variable configuration for API URLs and CORS origins.
- Add interactive visual page thumbnails for reordering, splitting, and watermark placement.

---

## Author and License

Created for the **PDFHub – Online PDF Toolkit** project. No license file is currently included in this repository.
