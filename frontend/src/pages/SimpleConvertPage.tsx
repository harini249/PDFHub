import { useRef, useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FileText,
  Loader2,
  RotateCcw,
  Upload,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import {
  convertSingleFile,
  extractApiError,
  triggerBlobDownload,
} from '../services/pdfApi'

const MAX_FILE_SIZE_MB = 25
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

interface SimpleConvertPageProps {
  title: string
  description: string
  accept: string
  allowedExt: string
  endpoint:
    | '/api/convert/word-to-pdf'
    | '/api/convert/excel-to-pdf'
    | '/api/convert/pdf-to-word'
  actionLabel: string
  downloadFilename: string
  icon: LucideIcon
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function SimpleConvertPage({
  title,
  description,
  accept,
  allowedExt,
  endpoint,
  actionLabel,
  downloadFilename,
  icon: Icon,
}: SimpleConvertPageProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  const handleFileSelected = (incoming: FileList | File[]) => {
    setError(null)
    setSuccessMessage(null)
    const selected = Array.from(incoming)[0]
    if (!selected) return

    if (!selected.name.toLowerCase().endsWith(allowedExt)) {
      setError(`"${selected.name}" is not a valid ${allowedExt.toUpperCase()} file.`)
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
    setError(null)
    setSuccessMessage(null)
  }

  const handleConvert = async () => {
    if (!file || isProcessing) return
    setError(null)
    setSuccessMessage(null)
    setIsProcessing(true)
    try {
      const blob = await convertSingleFile(endpoint, file)
      triggerBlobDownload(blob, downloadFilename)
      resetTool()
    } catch (err) {
      setError(await extractApiError(err, `Failed to convert ${title}.`))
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
              {title}
            </h1>
            <p className="mt-2 text-base text-gray-600 sm:text-lg">{description}</p>
          </div>

          {!file && (
            <div
              onDragOver={(e) => {
                e.preventDefault()
                setIsDragging(true)
              }}
              onDragLeave={(e) => {
                e.preventDefault()
                setIsDragging(false)
              }}
              onDrop={(e) => {
                e.preventDefault()
                setIsDragging(false)
                if (e.dataTransfer.files.length > 0) handleFileSelected(e.dataTransfer.files)
              }}
              onClick={() => inputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  inputRef.current?.click()
                }
              }}
              className={`mt-8 cursor-pointer rounded-2xl border-2 border-dashed px-6 py-14 text-center transition-all ${
                isDragging
                  ? 'border-red-500 bg-red-50/70'
                  : 'border-gray-300 bg-gray-50/60 hover:border-red-400 hover:bg-red-50/30'
              }`}
            >
              <input
                ref={inputRef}
                type="file"
                accept={accept}
                onChange={(e) => {
                  if (e.target.files?.length) {
                    handleFileSelected(e.target.files)
                    e.target.value = ''
                  }
                }}
                className="hidden"
              />
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-red-100 text-red-600">
                <Upload className="h-7 w-7" />
              </div>
              <p className="mt-4 text-base font-semibold text-gray-900">
                Drop your {allowedExt.toUpperCase()} file here
              </p>
              <p className="mt-1 text-sm text-gray-500">
                or <span className="font-semibold text-red-600">browse files</span>
              </p>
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
            <div className="mt-8 space-y-6">
              <div className="flex items-center justify-between gap-4 rounded-xl border border-gray-200 bg-white p-4 shadow-xs">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-red-50 text-red-600">
                    <FileText className="h-6 w-6" />
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-gray-900">{file.name}</p>
                    <p className="text-xs text-gray-500">{formatFileSize(file.size)}</p>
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

              <div className="flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  onClick={handleConvert}
                  disabled={isProcessing}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-red-700 disabled:bg-gray-300"
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Converting...
                    </>
                  ) : (
                    <>
                      <Icon className="h-4 w-4" />
                      {actionLabel}
                    </>
                  )}
                </button>
                <button
                  type="button"
                  onClick={resetTool}
                  disabled={isProcessing}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-gray-300 bg-white px-5 py-3 text-sm font-semibold text-gray-700 hover:border-red-300 hover:text-red-600"
                >
                  <RotateCcw className="h-4 w-4" />
                  Start New
                </button>
              </div>
            </div>
          )}
        </div>
      </main>
      <Footer />
    </div>
  )
}
