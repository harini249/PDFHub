import { useRef, useState } from 'react'
import { Upload } from 'lucide-react'

interface PdfDropzoneProps {
  onFilesSelected: (files: FileList | File[]) => void
  compact?: boolean
  multiple?: boolean
}

export function PdfDropzone({
  onFilesSelected,
  compact = false,
  multiple = true,
}: PdfDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [isDragging, setIsDragging] = useState(false)

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setIsDragging(false)
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      onFilesSelected(e.dataTransfer.files)
    }
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      onFilesSelected(e.target.files)
      e.target.value = ''
    }
  }

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          inputRef.current?.click()
        }
      }}
      className={`cursor-pointer rounded-2xl border-2 border-dashed text-center transition-all ${
        isDragging
          ? 'border-red-500 bg-red-50/70'
          : 'border-gray-300 bg-gray-50/60 hover:border-red-400 hover:bg-red-50/30'
      } ${compact ? 'px-6 py-6' : 'px-6 py-14 sm:py-16'}`}
    >
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf,.pdf"
        multiple={multiple}
        onChange={handleInputChange}
        className="hidden"
      />
      <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-red-100 text-red-600">
        <Upload className="h-7 w-7" />
      </div>
      <p className="mt-4 text-base font-semibold text-gray-900">
        {compact
          ? 'Add more PDF files'
          : multiple
            ? 'Drop PDF files here'
            : 'Drop a PDF file here'}
      </p>
      <p className="mt-1 text-sm text-gray-500">
        or{' '}
        <span className="font-semibold text-red-600 underline-offset-2 hover:underline">
          browse files
        </span>{' '}
        from your device
      </p>
      <p className="mt-2 text-xs text-gray-400">PDF files only</p>
    </div>
  )
}
