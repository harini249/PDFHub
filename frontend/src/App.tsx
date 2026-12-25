import {
  ArrowUpDown,
  FileMinus,
  FileOutput,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  Scissors,
} from 'lucide-react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { SinglePdfToolPage } from './components/SinglePdfToolPage'
import { AddImagePage } from './pages/AddImagePage'
import { AddPageNumbersPage } from './pages/AddPageNumbersPage'
import { AddTextPage } from './pages/AddTextPage'
import { AddWatermarkPage } from './pages/AddWatermarkPage'
import { CompressPdfPage } from './pages/CompressPdfPage'
import { HomePage } from './pages/HomePage'
import { ImageToPdfPage } from './pages/ImageToPdfPage'
import { MergePdfPage } from './pages/MergePdfPage'
import { PdfToJpgPage } from './pages/PdfToJpgPage'
import { ProtectPdfPage } from './pages/ProtectPdfPage'
import { RotatePdfPage } from './pages/RotatePdfPage'
import { SimpleConvertPage } from './pages/SimpleConvertPage'
import { UnlockPdfPage } from './pages/UnlockPdfPage'
import {
  extractPdfPages,
  removePdfPages,
  reorderPdfFile,
  splitPdfFile,
} from './services/pdfApi'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/merge-pdf" element={<MergePdfPage />} />
        <Route
          path="/split-pdf"
          element={
            <SinglePdfToolPage
              title="Split PDF"
              description="Separate one PDF into multiple files by page ranges."
              inputLabel="Page Ranges"
              inputPlaceholder="e.g. 1-3, 4-6, 7-10"
              inputHelper="Enter comma-separated page ranges. Each range becomes a separate PDF inside a ZIP file."
              actionLabel="Split PDF"
              processingLabel="Splitting..."
              downloadFilename="split_pdfs.zip"
              icon={Scissors}
              onProcess={splitPdfFile}
            />
          }
        />
        <Route
          path="/extract-pages"
          element={
            <SinglePdfToolPage
              title="Extract Pages"
              description="Pull out specific pages from your PDF to create a new document."
              inputLabel="Pages to Extract"
              inputPlaceholder="e.g. 1, 3, 5-7"
              inputHelper="Enter comma-separated page numbers or ranges. Selected pages are preserved in the exact order entered."
              actionLabel="Extract Pages"
              processingLabel="Extracting..."
              downloadFilename="extracted_pages.pdf"
              icon={FileOutput}
              onProcess={extractPdfPages}
            />
          }
        />
        <Route
          path="/remove-pages"
          element={
            <SinglePdfToolPage
              title="Remove Pages"
              description="Delete unwanted pages from your PDF document in seconds."
              inputLabel="Pages to Remove"
              inputPlaceholder="e.g. 2, 4, 6-8"
              inputHelper="Enter comma-separated page numbers or ranges to remove. At least one page must remain."
              actionLabel="Remove Pages"
              processingLabel="Removing..."
              downloadFilename="pages_removed.pdf"
              icon={FileMinus}
              onProcess={removePdfPages}
            />
          }
        />
        <Route
          path="/reorder-pdf"
          element={
            <SinglePdfToolPage
              title="Reorder PDF"
              description="Rearrange PDF pages into the exact sequence you need."
              inputLabel="New Page Order"
              inputPlaceholder="e.g. 3, 1, 2, 4"
              inputHelper="Enter every page number from 1 to the total page count, separated by commas."
              actionLabel="Reorder PDF"
              processingLabel="Reordering..."
              downloadFilename="reordered.pdf"
              icon={ArrowUpDown}
              onProcess={reorderPdfFile}
            />
          }
        />
        <Route path="/rotate-pdf" element={<RotatePdfPage />} />
        <Route path="/compress-pdf" element={<CompressPdfPage />} />
        <Route path="/protect-pdf" element={<ProtectPdfPage />} />
        <Route path="/unlock-pdf" element={<UnlockPdfPage />} />
        <Route
          path="/jpg-to-pdf"
          element={
            <ImageToPdfPage
              title="JPG to PDF"
              description="Convert JPG/JPEG images into a clean, shareable PDF document."
              accept=".jpg,.jpeg,image/jpeg"
              allowedExts={['.jpg', '.jpeg']}
              endpoint="/api/convert/jpg-to-pdf"
              downloadFilename="images_to_pdf.pdf"
            />
          }
        />
        <Route
          path="/png-to-pdf"
          element={
            <ImageToPdfPage
              title="PNG to PDF"
              description="Turn PNG images into high-quality PDF files in one click."
              accept=".png,image/png"
              allowedExts={['.png']}
              endpoint="/api/convert/png-to-pdf"
              downloadFilename="png_to_pdf.pdf"
            />
          }
        />
        <Route
          path="/word-to-pdf"
          element={
            <SimpleConvertPage
              title="Word to PDF"
              description="Convert DOCX documents into universally readable PDFs."
              accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              allowedExt=".docx"
              endpoint="/api/convert/word-to-pdf"
              actionLabel="Convert to PDF"
              downloadFilename="word_to_pdf.pdf"
              icon={FileText}
            />
          }
        />
        <Route
          path="/excel-to-pdf"
          element={
            <SimpleConvertPage
              title="Excel to PDF"
              description="Transform XLSX spreadsheets into cleanly formatted PDF pages."
              accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              allowedExt=".xlsx"
              endpoint="/api/convert/excel-to-pdf"
              actionLabel="Convert to PDF"
              downloadFilename="excel_to_pdf.pdf"
              icon={FileSpreadsheet}
            />
          }
        />
        <Route
          path="/pdf-to-word"
          element={
            <SimpleConvertPage
              title="PDF to Word"
              description="Convert text-based PDF files into editable DOCX documents."
              accept=".pdf,application/pdf"
              allowedExt=".pdf"
              endpoint="/api/convert/pdf-to-word"
              actionLabel="Convert to Word"
              downloadFilename="pdf_to_word.docx"
              icon={FilePlus2}
            />
          }
        />
        <Route path="/pdf-to-jpg" element={<PdfToJpgPage />} />
        <Route path="/add-text" element={<AddTextPage />} />
        <Route path="/add-image" element={<AddImagePage />} />
        <Route path="/add-page-numbers" element={<AddPageNumbersPage />} />
        <Route path="/add-watermark" element={<AddWatermarkPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
