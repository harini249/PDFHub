import { useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileText,
  ImagePlus,
  Loader2,
  RotateCcw,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { PdfDropzone } from '../components/PdfDropzone'
import {
  addImageToPdf,
  extractApiError,
  getPdfInfo,
  triggerBlobDownload,
} from '../services/pdfApi'

export function AddImagePage() {
  const [file, setFile] = useState<File | null>(null)
  const [imageFile, setImageFile] = useState<File | null>(null)
  const [totalPages, setTotalPages] = useState<number | null>(null)
  const [pageNumber, setPageNumber] = useState(1)
  const [position, setPosition] = useState('center')
  const [widthPercent, setWidthPercent] = useState(35)
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const handlePdfSelected = async (incoming: FileList | File[]) => {
    setError(null)
    setSuccessMessage(null)
    const selected = Array.from(incoming)[0]
    if (!selected) return
    if (!selected.name.toLowerCase().endsWith('.pdf')) {
      setError(`"${selected.name}" is not a valid PDF file.`)
      return
    }
    setFile(selected)
    try {
      const info = await getPdfInfo(selected)
      setTotalPages(info.total_pages)
      setPageNumber(1)
    } catch (err) {
      setFile(null)
      setError(await extractApiError(err, 'Failed to read PDF file.'))
    }
  }

  const resetTool = () => {
    setFile(null)
    setImageFile(null)
    setTotalPages(null)
    setError(null)
    setSuccessMessage(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || !imageFile || isProcessing) return
    setError(null)
    setSuccessMessage(null)
    setIsProcessing(true)
    try {
      const blob = await addImageToPdf(file, imageFile, pageNumber, position, widthPercent)
      triggerBlobDownload(blob, 'image_added.pdf')
      resetTool()
    } catch (err) {
      setError(await extractApiError(err, 'Failed to add image to PDF.'))
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-white text-gray-900">
      <Navbar />
      <main className="flex-1 px-4 py-10 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl">
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-gray-600 hover:text-red-600">
            <ArrowLeft className="h-4 w-4" />
            Back to Home
          </Link>
          <div className="mt-4 text-center">
            <h1 className="text-3xl font-extrabold tracking-tight text-gray-900 sm:text-4xl">Add Image to PDF</h1>
            <p className="mt-2 text-base text-gray-600 sm:text-lg">
              Place a JPG or PNG image onto any page of your PDF.
            </p>
          </div>

          {!file && <div className="mt-8"><PdfDropzone onFilesSelected={handlePdfSelected} multiple={false} /></div>}

          {error && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
              <div className="flex-1">{error}</div>
              <button type="button" onClick={() => setError(null)}><X className="h-4 w-4" /></button>
            </div>
          )}

          {successMessage && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-green-600" />
              <div className="flex-1">{successMessage}</div>
              <button type="button" onClick={() => setSuccessMessage(null)}><X className="h-4 w-4" /></button>
            </div>
          )}

          {file && (
            <form onSubmit={handleSubmit} className="mt-8 space-y-5">
              <div className="flex items-center justify-between gap-4 rounded-xl border border-gray-200 bg-white p-4">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-red-50 text-red-600"><FileText className="h-6 w-6" /></span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-gray-900">{file.name}</p>
                    <p className="text-xs text-gray-500">{totalPages !== null ? `${totalPages} pages` : 'Reading...'}</p>
                  </div>
                </div>
                <button type="button" onClick={resetTool} className="rounded-lg p-2 text-gray-400 hover:bg-red-50 hover:text-red-600"><X className="h-5 w-5" /></button>
              </div>

              <div>
                <label className="block text-sm font-semibold text-gray-800">Select Image (JPG or PNG)</label>
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                  onChange={(e) => setImageFile(e.target.files?.[0] ?? null)}
                  className="mt-1.5 block w-full rounded-xl border border-gray-300 bg-white p-2.5 text-sm file:mr-4 file:rounded-lg file:border-0 file:bg-red-50 file:px-4 file:py-1.5 file:text-sm file:font-semibold file:text-red-600"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-semibold uppercase text-gray-500">Target Page</label>
                  <input
                    type="number"
                    min={1}
                    max={totalPages ?? undefined}
                    value={pageNumber}
                    onChange={(e) => setPageNumber(Number(e.target.value))}
                    className="mt-1.5 w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-gray-500">Position</label>
                  <select
                    value={position}
                    onChange={(e) => setPosition(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="top-left">Top Left</option>
                    <option value="top-right">Top Right</option>
                    <option value="center">Center</option>
                    <option value="bottom-left">Bottom Left</option>
                    <option value="bottom-right">Bottom Right</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-gray-500">
                    Width ({widthPercent}%)
                  </label>
                  <input
                    type="range"
                    min={10}
                    max={90}
                    value={widthPercent}
                    onChange={(e) => setWidthPercent(Number(e.target.value))}
                    className="mt-3 w-full accent-red-600"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <button
                  type="submit"
                  disabled={isProcessing || !imageFile}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-sm font-semibold text-white hover:bg-red-700 disabled:bg-gray-300"
                >
                  {isProcessing ? <><Loader2 className="h-4 w-4 animate-spin" />Adding Image...</> : <><ImagePlus className="h-4 w-4" />Add Image</>}
                </button>
                <button type="button" onClick={resetTool} className="inline-flex items-center justify-center gap-2 rounded-xl border border-gray-300 bg-white px-5 py-3 text-sm font-semibold text-gray-700 hover:border-red-300 hover:text-red-600">
                  <RotateCcw className="h-4 w-4" />Start New
                </button>
              </div>
            </form>
          )}
        </div>
      </main>
      <Footer />
    </div>
  )
}
