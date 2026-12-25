import { useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileText,
  Loader2,
  RotateCcw,
  RotateCw,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { PdfDropzone } from '../components/PdfDropzone'
import {
  extractApiError,
  getPdfInfo,
  rotatePdfFile,
  triggerBlobDownload,
} from '../services/pdfApi'

const MAX_FILE_SIZE_MB = 25
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function RotatePdfPage() {
  const [file, setFile] = useState<File | null>(null)
  const [totalPages, setTotalPages] = useState<number | null>(null)
  const [angle, setAngle] = useState<90 | 180 | 270>(90)
  const [rotateAll, setRotateAll] = useState(true)
  const [pagesInput, setPagesInput] = useState('')
  const [isLoadingInfo, setIsLoadingInfo] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const handleFileSelected = async (incoming: FileList | File[]) => {
    setError(null)
    setSuccessMessage(null)
    const selected = Array.from(incoming)[0]
    if (!selected) return

    if (
      selected.type !== 'application/pdf' &&
      !selected.name.toLowerCase().endsWith('.pdf')
    ) {
      setError(`"${selected.name}" is not a valid PDF file.`)
      return
    }
    if (selected.size === 0) {
      setError(`"${selected.name}" is empty.`)
      return
    }
    if (selected.size > MAX_FILE_SIZE_BYTES) {
      setError(`"${selected.name}" exceeds the ${MAX_FILE_SIZE_MB} MB limit.`)
      return
    }

    setFile(selected)
    setTotalPages(null)
    setIsLoadingInfo(true)
    try {
      const info = await getPdfInfo(selected)
      setTotalPages(info.total_pages)
    } catch (err) {
      setFile(null)
      setError(await extractApiError(err, 'Failed to read PDF file.'))
    } finally {
      setIsLoadingInfo(false)
    }
  }

  const resetTool = () => {
    setFile(null)
    setTotalPages(null)
    setAngle(90)
    setRotateAll(true)
    setPagesInput('')
    setError(null)
    setSuccessMessage(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || isProcessing || isLoadingInfo) return
    if (!rotateAll && !pagesInput.trim()) {
      setError('Please enter page numbers/ranges or select Rotate All Pages.')
      return
    }

    setError(null)
    setSuccessMessage(null)
    setIsProcessing(true)
    try {
      const blob = await rotatePdfFile(file, angle, pagesInput.trim(), rotateAll)
      triggerBlobDownload(blob, 'rotated.pdf')
      resetTool()
    } catch (err) {
      setError(await extractApiError(err, 'Failed to rotate PDF.'))
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-white text-gray-900">
      <Navbar />
      <main className="flex-1 px-4 py-10 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl">
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-gray-600 transition-colors hover:text-red-600"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Home
          </Link>

          <div className="mt-4 text-center">
            <h1 className="text-3xl font-extrabold tracking-tight text-gray-900 sm:text-4xl">
              Rotate PDF
            </h1>
            <p className="mt-2 text-base text-gray-600 sm:text-lg">
              Rotate individual or all PDF pages clockwise by 90°, 180°, or 270°.
            </p>
          </div>

          {!file && (
            <div className="mt-8">
              <PdfDropzone onFilesSelected={handleFileSelected} multiple={false} />
            </div>
          )}

          {error && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
              <div className="flex-1">{error}</div>
              <button type="button" onClick={() => setError(null)} aria-label="Dismiss error">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {successMessage && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-green-600" />
              <div className="flex-1">{successMessage}</div>
              <button type="button" onClick={() => setSuccessMessage(null)} aria-label="Dismiss success">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {file && (
            <form onSubmit={handleSubmit} className="mt-8 space-y-6">
              <div className="flex items-center justify-between gap-4 rounded-xl border border-gray-200 bg-white p-4 shadow-xs">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-red-50 text-red-600">
                    <FileText className="h-6 w-6" />
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-gray-900">{file.name}</p>
                    <p className="text-xs text-gray-500">
                      {formatFileSize(file.size)}
                      {isLoadingInfo && ' • Reading pages...'}
                      {totalPages !== null && ` • ${totalPages} pages`}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={resetTool}
                  disabled={isProcessing}
                  className="rounded-lg p-2 text-gray-400 hover:bg-red-50 hover:text-red-600"
                  aria-label="Remove file"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div>
                <span className="block text-sm font-semibold text-gray-800">
                  Clockwise Rotation Angle
                </span>
                <div className="mt-2 grid grid-cols-3 gap-3">
                  {([90, 180, 270] as const).map((deg) => (
                    <button
                      key={deg}
                      type="button"
                      onClick={() => setAngle(deg)}
                      className={`rounded-xl border px-4 py-2.5 text-sm font-semibold transition-colors ${
                        angle === deg
                          ? 'border-red-600 bg-red-50 text-red-600'
                          : 'border-gray-300 bg-white text-gray-700 hover:border-red-300'
                      }`}
                    >
                      {deg}°
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <label className="flex items-center gap-2.5 text-sm font-medium text-gray-800">
                  <input
                    type="checkbox"
                    checked={rotateAll}
                    onChange={(e) => setRotateAll(e.target.checked)}
                    className="h-4 w-4 rounded border-gray-300 text-red-600 focus:ring-red-500"
                  />
                  Rotate all pages
                </label>

                {!rotateAll && (
                  <div>
                    <label htmlFor="rotate-pages" className="block text-sm font-semibold text-gray-800">
                      Pages to Rotate
                    </label>
                    <input
                      id="rotate-pages"
                      type="text"
                      value={pagesInput}
                      onChange={(e) => setPagesInput(e.target.value)}
                      placeholder="e.g. 1, 3, 5-7"
                      disabled={isProcessing}
                      className="mt-2 w-full rounded-xl border border-gray-300 px-4 py-3 text-sm text-gray-900 focus:border-red-500 focus:outline-none focus:ring-2 focus:ring-red-500/20"
                    />
                  </div>
                )}
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <button
                  type="submit"
                  disabled={isProcessing || isLoadingInfo || (!rotateAll && !pagesInput.trim())}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-gray-300 disabled:text-gray-500"
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Rotating...
                    </>
                  ) : (
                    <>
                      <RotateCw className="h-4 w-4" />
                      Rotate PDF
                    </>
                  )}
                </button>
                <button
                  type="button"
                  onClick={resetTool}
                  disabled={isProcessing}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-gray-300 bg-white px-5 py-3 text-sm font-semibold text-gray-700 transition-colors hover:border-red-300 hover:text-red-600"
                >
                  <RotateCcw className="h-4 w-4" />
                  Start New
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
