import { useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileText,
  Loader2,
  Minimize2,
  RotateCcw,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { PdfDropzone } from '../components/PdfDropzone'
import {
  compressPdfFile,
  extractApiError,
  triggerBlobDownload,
} from '../services/pdfApi'

const MAX_FILE_SIZE_MB = 25
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

type CompressionLevel = 'low' | 'recommended' | 'high'

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function CompressPdfPage() {
  const [file, setFile] = useState<File | null>(null)
  const [level, setLevel] = useState<CompressionLevel>('recommended')
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [resultInfo, setResultInfo] = useState<{
    originalSize: number
    compressedSize: number
  } | null>(null)

  const handleFileSelected = (incoming: FileList | File[]) => {
    setError(null)
    setResultInfo(null)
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
  }

  const resetTool = () => {
    setFile(null)
    setLevel('recommended')
    setError(null)
    setResultInfo(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || isProcessing) return

    setError(null)
    setResultInfo(null)
    setIsProcessing(true)

    try {
      const blob = await compressPdfFile(file, level)
      triggerBlobDownload(blob, 'compressed.pdf')
      resetTool()
    } catch (err) {
      setError(await extractApiError(err, 'Failed to compress PDF.'))
    } finally {
      setIsProcessing(false)
    }
  }

  const reductionPercent = resultInfo
    ? ((resultInfo.originalSize - resultInfo.compressedSize) /
        resultInfo.originalSize) *
      100
    : 0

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
              Compress PDF
            </h1>
            <p className="mt-2 text-base text-gray-600 sm:text-lg">
              Reduce your PDF file size while preserving document readability.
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

          {resultInfo && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-green-600" />
              <div className="flex-1">
                <p className="font-semibold">
                  Downloaded compressed.pdf ({formatFileSize(resultInfo.compressedSize)}).
                </p>
                {reductionPercent > 0 ? (
                  <p className="mt-1">
                    Reduced from {formatFileSize(resultInfo.originalSize)} to{' '}
                    {formatFileSize(resultInfo.compressedSize)} (
                    {reductionPercent.toFixed(1)}% smaller).
                  </p>
                ) : (
                  <p className="mt-1">
                    This PDF is already tightly optimized; the output size (
                    {formatFileSize(resultInfo.compressedSize)}) could not be reduced further without degrading quality.
                  </p>
                )}
              </div>
              <button type="button" onClick={() => setResultInfo(null)} aria-label="Dismiss result">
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
                      Original size: {formatFileSize(file.size)}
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
                  Compression Level
                </span>
                <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {(
                    [
                      { id: 'low', label: 'Low', desc: 'Light cleanup, highest quality' },
                      { id: 'recommended', label: 'Recommended', desc: 'Balanced size & quality' },
                      { id: 'high', label: 'High', desc: 'Maximum size reduction' },
                    ] as const
                  ).map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setLevel(opt.id)}
                      className={`rounded-xl border p-3.5 text-left transition-colors ${
                        level === opt.id
                          ? 'border-red-600 bg-red-50 text-red-700'
                          : 'border-gray-300 bg-white text-gray-700 hover:border-red-300'
                      }`}
                    >
                      <p className="text-sm font-semibold">{opt.label}</p>
                      <p className="mt-0.5 text-xs opacity-80">{opt.desc}</p>
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <button
                  type="submit"
                  disabled={isProcessing}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-gray-300 disabled:text-gray-500"
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Compressing...
                    </>
                  ) : (
                    <>
                      <Minimize2 className="h-4 w-4" />
                      Compress PDF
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
