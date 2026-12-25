import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  CheckCircle2,
  FileImage,
  Loader2,
  RotateCcw,
  Upload,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import {
  extractApiError,
  imagesToPdf,
  triggerBlobDownload,
} from '../services/pdfApi'

const MAX_FILE_SIZE_MB = 25
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

interface ImageItem {
  id: string
  file: File
  previewUrl: string
}

interface ImageToPdfPageProps {
  title: string
  description: string
  accept: string
  allowedExts: string[]
  endpoint: '/api/convert/jpg-to-pdf' | '/api/convert/png-to-pdf'
  downloadFilename: string
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function ImageToPdfPage({
  title,
  description,
  accept,
  allowedExts,
  endpoint,
  downloadFilename,
}: ImageToPdfPageProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [images, setImages] = useState<ImageItem[]>([])
  const [orientation, setOrientation] = useState<'portrait' | 'landscape'>('portrait')
  const [pageSize, setPageSize] = useState<'a4' | 'fit'>('a4')
  const [margin, setMargin] = useState<'none' | 'small' | 'large'>('small')
  const [isDragging, setIsDragging] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  useEffect(() => {
    return () => {
      images.forEach((img) => URL.revokeObjectURL(img.previewUrl))
    }
  }, [images])

  const handleFilesSelected = (incoming: FileList | File[]) => {
    setError(null)
    setSuccessMessage(null)
    const errors: string[] = []
    const accepted: ImageItem[] = []

    for (const file of Array.from(incoming)) {
      const lower = file.name.toLowerCase()
      if (!allowedExts.some((ext) => lower.endsWith(ext))) {
        errors.push(`"${file.name}" is not a supported ${allowedExts.join('/')} image.`)
        continue
      }
      if (file.size === 0) {
        errors.push(`"${file.name}" is empty.`)
        continue
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        errors.push(`"${file.name}" exceeds the ${MAX_FILE_SIZE_MB} MB limit.`)
        continue
      }
      accepted.push({
        id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
        file,
        previewUrl: URL.createObjectURL(file),
      })
    }

    if (accepted.length > 0) {
      setImages((prev) => [...prev, ...accepted])
    }
    if (errors.length > 0) {
      setError(errors.join(' '))
    }
  }

  const moveImage = (index: number, direction: -1 | 1) => {
    const target = index + direction
    if (target < 0 || target >= images.length) return
    setImages((prev) => {
      const next = [...prev]
      const [moved] = next.splice(index, 1)
      next.splice(target, 0, moved)
      return next
    })
  }

  const removeImage = (id: string) => {
    setImages((prev) => {
      const target = prev.find((i) => i.id === id)
      if (target) URL.revokeObjectURL(target.previewUrl)
      return prev.filter((i) => i.id !== id)
    })
    setSuccessMessage(null)
  }

  const resetTool = () => {
    images.forEach((img) => URL.revokeObjectURL(img.previewUrl))
    setImages([])
    setOrientation('portrait')
    setPageSize('a4')
    setMargin('small')
    setError(null)
    setSuccessMessage(null)
  }

  const handleConvert = async () => {
    if (images.length === 0 || isProcessing) return
    setError(null)
    setSuccessMessage(null)
    setIsProcessing(true)
    try {
      const blob = await imagesToPdf(
        endpoint,
        images.map((i) => i.file),
        orientation,
        pageSize,
        margin
      )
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
        <div className="mx-auto max-w-4xl">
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
              if (e.dataTransfer.files.length > 0) handleFilesSelected(e.dataTransfer.files)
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
            className={`mt-8 cursor-pointer rounded-2xl border-2 border-dashed text-center transition-all ${
              isDragging
                ? 'border-red-500 bg-red-50/70'
                : 'border-gray-300 bg-gray-50/60 hover:border-red-400 hover:bg-red-50/30'
            } ${images.length > 0 ? 'px-6 py-6' : 'px-6 py-14'}`}
          >
            <input
              ref={inputRef}
              type="file"
              accept={accept}
              multiple
              onChange={(e) => {
                if (e.target.files?.length) {
                  handleFilesSelected(e.target.files)
                  e.target.value = ''
                }
              }}
              className="hidden"
            />
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-red-100 text-red-600">
              <Upload className="h-6 w-6" />
            </div>
            <p className="mt-3 text-base font-semibold text-gray-900">
              {images.length > 0 ? 'Add more images' : 'Drop images here or click to browse'}
            </p>
            <p className="mt-1 text-xs text-gray-400">
              Allowed: {allowedExts.join(', ').toUpperCase()}
            </p>
          </div>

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

          {images.length > 0 && (
            <div className="mt-8 space-y-6">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-gray-500">
                    Orientation
                  </label>
                  <select
                    value={orientation}
                    onChange={(e) => setOrientation(e.target.value as 'portrait' | 'landscape')}
                    className="mt-1.5 w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="portrait">Portrait</option>
                    <option value="landscape">Landscape</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-gray-500">
                    Page Size
                  </label>
                  <select
                    value={pageSize}
                    onChange={(e) => setPageSize(e.target.value as 'a4' | 'fit')}
                    className="mt-1.5 w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="a4">A4</option>
                    <option value="fit">Fit to Image</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-gray-500">
                    Margin
                  </label>
                  <select
                    value={margin}
                    onChange={(e) => setMargin(e.target.value as 'none' | 'small' | 'large')}
                    className="mt-1.5 w-full rounded-xl border border-gray-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="none">None</option>
                    <option value="small">Small</option>
                    <option value="large">Large</option>
                  </select>
                </div>
              </div>

              <ul className="space-y-2.5">
                {images.map((item, idx) => (
                  <li
                    key={item.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-3 shadow-xs"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <img
                        src={item.previewUrl}
                        alt={item.file.name}
                        className="h-12 w-12 shrink-0 rounded-lg border border-gray-200 object-cover"
                      />
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-gray-900">
                          {idx + 1}. {item.file.name}
                        </p>
                        <p className="text-xs text-gray-500">{formatFileSize(item.file.size)}</p>
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      <button
                        type="button"
                        onClick={() => moveImage(idx, -1)}
                        disabled={idx === 0}
                        className="rounded-lg p-1.5 text-gray-500 hover:bg-gray-100 disabled:opacity-30"
                        aria-label="Move up"
                      >
                        <ArrowUp className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => moveImage(idx, 1)}
                        disabled={idx === images.length - 1}
                        className="rounded-lg p-1.5 text-gray-500 hover:bg-gray-100 disabled:opacity-30"
                        aria-label="Move down"
                      >
                        <ArrowDown className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => removeImage(item.id)}
                        className="rounded-lg p-1.5 text-gray-400 hover:bg-red-50 hover:text-red-600"
                        aria-label="Remove image"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>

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
                      <FileImage className="h-4 w-4" />
                      Convert to PDF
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
