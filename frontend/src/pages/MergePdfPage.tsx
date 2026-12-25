import { useState } from 'react'
import axios from 'axios'
import {
  AlertCircle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  CheckCircle2,
  FileText,
  GripVertical,
  Loader2,
  Merge,
  Trash2,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { PdfDropzone } from '../components/PdfDropzone'
import { mergePdfFiles } from '../services/pdfApi'

const MAX_FILE_SIZE_MB = 25
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

interface SelectedPdf {
  id: string
  file: File
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function isPdfFile(file: File): boolean {
  return (
    file.type === 'application/pdf' ||
    file.name.toLowerCase().endsWith('.pdf')
  )
}

export function MergePdfPage() {
  const [files, setFiles] = useState<SelectedPdf[]>([])
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [isMerging, setIsMerging] = useState(false)
  const [draggedIndex, setDraggedIndex] = useState<number | null>(null)

  const handleFilesSelected = (incoming: FileList | File[]) => {
    setError(null)
    setSuccessMessage(null)

    const incomingArray = Array.from(incoming)
    const errors: string[] = []
    const accepted: SelectedPdf[] = []

    for (const file of incomingArray) {
      if (!isPdfFile(file)) {
        errors.push(`"${file.name}" is not a valid PDF file.`)
        continue
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        errors.push(
          `"${file.name}" exceeds the ${MAX_FILE_SIZE_MB} MB file size limit.`
        )
        continue
      }
      const isDuplicate =
        files.some(
          (item) =>
            item.file.name === file.name && item.file.size === file.size
        ) ||
        accepted.some(
          (item) =>
            item.file.name === file.name && item.file.size === file.size
        )
      if (isDuplicate) {
        errors.push(`"${file.name}" is already selected.`)
        continue
      }

      accepted.push({
        id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
        file,
      })
    }

    if (accepted.length > 0) {
      setFiles((prev) => [...prev, ...accepted])
    }
    if (errors.length > 0) {
      setError(errors.join(' '))
    }
  }

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((item) => item.id !== id))
    setSuccessMessage(null)
  }

  const clearAll = () => {
    setFiles([])
    setError(null)
    setSuccessMessage(null)
  }

  const moveFile = (index: number, direction: -1 | 1) => {
    const target = index + direction
    if (target < 0 || target >= files.length) return
    setFiles((prev) => {
      const next = [...prev]
      const [moved] = next.splice(index, 1)
      next.splice(target, 0, moved)
      return next
    })
  }

  const handleDragStart = (index: number) => {
    setDraggedIndex(index)
  }

  const handleDragOverItem = (
    e: React.DragEvent<HTMLLIElement>,
    index: number
  ) => {
    e.preventDefault()
    if (draggedIndex === null || draggedIndex === index) return
    setFiles((prev) => {
      const next = [...prev]
      const [moved] = next.splice(draggedIndex, 1)
      next.splice(index, 0, moved)
      return next
    })
    setDraggedIndex(index)
  }

  const handleDragEnd = () => {
    setDraggedIndex(null)
  }

  const handleMergeClick = async () => {
    if (isMerging) return
    if (files.length < 2) {
      setError('Please select at least 2 PDF files to merge.')
      return
    }

    setError(null)
    setSuccessMessage(null)
    setIsMerging(true)

    try {
      const mergedBlob = await mergePdfFiles(files.map((item) => item.file))
      const url = window.URL.createObjectURL(mergedBlob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'merged.pdf'
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
      setSuccessMessage('Successfully merged PDFs into merged.pdf.')
    } catch (err) {
      if (axios.isAxiosError(err)) {
        if (err.response?.data instanceof Blob) {
          try {
            const text = await err.response.data.text()
            const parsed = JSON.parse(text) as { detail?: string }
            setError(parsed.detail || 'Failed to merge PDF files.')
          } catch {
            setError('Failed to merge PDF files.')
          }
        } else {
          setError(
            err.message ||
              'Unable to reach the PDFHub backend server at http://127.0.0.1:8000.'
          )
        }
      } else {
        setError('An unexpected error occurred while merging PDF files.')
      }
    } finally {
      setIsMerging(false)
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
              Merge PDF
            </h1>
            <p className="mt-2 text-base text-gray-600 sm:text-lg">
              Combine multiple PDF files into one document.
            </p>
          </div>

          <div className="mt-8">
            <PdfDropzone
              onFilesSelected={handleFilesSelected}
              compact={files.length > 0}
            />
          </div>

          {error && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
              <div className="flex-1">{error}</div>
              <button
                type="button"
                onClick={() => setError(null)}
                className="text-red-500 hover:text-red-700"
                aria-label="Dismiss error"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {successMessage && (
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-green-600" />
              <div className="flex-1">{successMessage}</div>
              <button
                type="button"
                onClick={() => setSuccessMessage(null)}
                className="text-green-600 hover:text-green-800"
                aria-label="Dismiss success"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {files.length > 0 && (
            <div className="mt-8">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-gray-500">
                  Selected Files ({files.length})
                </h2>
                <button
                  type="button"
                  onClick={clearAll}
                  className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium text-gray-600 transition-colors hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-4 w-4" />
                  Clear All
                </button>
              </div>

              <ul className="space-y-2.5">
                {files.map((item, index) => (
                  <li
                    key={item.id}
                    draggable
                    onDragStart={() => handleDragStart(index)}
                    onDragOver={(e) => handleDragOverItem(e, index)}
                    onDragEnd={handleDragEnd}
                    className={`flex items-center justify-between gap-3 rounded-xl border bg-white p-3.5 shadow-xs transition-all ${
                      draggedIndex === index
                        ? 'border-red-400 opacity-60'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span
                        className="cursor-grab text-gray-400 hover:text-gray-600"
                        title="Drag to reorder"
                      >
                        <GripVertical className="h-5 w-5" />
                      </span>
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-red-50 text-red-600">
                        <FileText className="h-5 w-5" />
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-gray-900">
                          {index + 1}. {item.file.name}
                        </p>
                        <p className="text-xs text-gray-500">
                          {formatFileSize(item.file.size)}
                        </p>
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-1">
                      <button
                        type="button"
                        onClick={() => moveFile(index, -1)}
                        disabled={index === 0}
                        className="rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100 hover:text-gray-900 disabled:cursor-not-allowed disabled:opacity-30"
                        aria-label={`Move ${item.file.name} up`}
                        title="Move up"
                      >
                        <ArrowUp className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => moveFile(index, 1)}
                        disabled={index === files.length - 1}
                        className="rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100 hover:text-gray-900 disabled:cursor-not-allowed disabled:opacity-30"
                        aria-label={`Move ${item.file.name} down`}
                        title="Move down"
                      >
                        <ArrowDown className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => removeFile(item.id)}
                        className="rounded-lg p-1.5 text-gray-400 transition-colors hover:bg-red-50 hover:text-red-600"
                        aria-label={`Remove ${item.file.name}`}
                        title="Remove file"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>

              <div className="mt-6 flex flex-col items-center justify-between gap-4 border-t border-gray-100 pt-6 sm:flex-row">
                <p className="text-sm text-gray-500">
                  {files.length < 2
                    ? 'Select at least 2 PDF files to enable merging.'
                    : 'Drag items or use arrows to set the merge order.'}
                </p>
                <button
                  type="button"
                  onClick={handleMergeClick}
                  disabled={files.length < 2 || isMerging}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-gray-300 disabled:text-gray-500 sm:w-auto"
                >
                  {isMerging ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Merging...
                    </>
                  ) : (
                    <>
                      <Merge className="h-4 w-4" />
                      Merge PDF
                    </>
                  )}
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
