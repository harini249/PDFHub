import axios from 'axios'

const API_BASE_URL = 'http://127.0.0.1:8000'

export interface PdfInfoResponse {
  filename: string
  total_pages: number
}

export async function getPdfInfo(file: File): Promise<PdfInfoResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const response = await axios.post<PdfInfoResponse>(
    `${API_BASE_URL}/api/pdf/info`,
    formData
  )
  return response.data
}

export async function mergePdfFiles(files: File[]): Promise<Blob> {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/merge`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function splitPdfFile(file: File, ranges: string): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('ranges', ranges)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/split`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function extractPdfPages(file: File, pages: string): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('pages', pages)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/extract`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function removePdfPages(file: File, pages: string): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('pages', pages)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/remove`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function reorderPdfFile(file: File, order: string): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('order', order)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/reorder`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function rotatePdfFile(
  file: File,
  angle: 90 | 180 | 270,
  pages: string,
  rotateAll: boolean
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('angle', String(angle))
  formData.append('rotate_all', String(rotateAll))
  if (!rotateAll) {
    formData.append('pages', pages)
  }
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/rotate`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function compressPdfFile(
  file: File,
  level: 'low' | 'recommended' | 'high'
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('level', level)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/compress`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function protectPdfFile(
  file: File,
  password: string,
  confirmPassword: string
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('password', password)
  formData.append('confirm_password', confirmPassword)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/protect`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function unlockPdfFile(file: File, password: string): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('password', password)
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/unlock`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function imagesToPdf(
  endpoint: '/api/convert/jpg-to-pdf' | '/api/convert/png-to-pdf',
  files: File[],
  orientation: 'portrait' | 'landscape',
  pageSize: 'a4' | 'fit',
  margin: 'none' | 'small' | 'large'
): Promise<Blob> {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  formData.append('orientation', orientation)
  formData.append('page_size', pageSize)
  formData.append('margin', margin)
  const response = await axios.post<Blob>(`${API_BASE_URL}${endpoint}`, formData, {
    responseType: 'blob',
  })
  return response.data
}

export async function convertSingleFile(
  endpoint:
    | '/api/convert/word-to-pdf'
    | '/api/convert/excel-to-pdf'
    | '/api/convert/pdf-to-word',
  file: File
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  const response = await axios.post<Blob>(`${API_BASE_URL}${endpoint}`, formData, {
    responseType: 'blob',
  })
  return response.data
}

export async function pdfToJpg(
  file: File,
  pages: string,
  dpi: number
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  if (pages.trim()) formData.append('pages', pages.trim())
  formData.append('dpi', String(dpi))
  const response = await axios.post<Blob>(`${API_BASE_URL}/api/pdf/to-jpg`, formData, {
    responseType: 'blob',
  })
  return response.data
}

export async function addTextToPdf(
  file: File,
  pageNumber: number,
  text: string,
  fontSize: number,
  color: string,
  position: string
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('page_number', String(pageNumber))
  formData.append('text', text)
  formData.append('font_size', String(fontSize))
  formData.append('color', color)
  formData.append('position', position)
  const response = await axios.post<Blob>(`${API_BASE_URL}/api/pdf/add-text`, formData, {
    responseType: 'blob',
  })
  return response.data
}

export async function addImageToPdf(
  file: File,
  image: File,
  pageNumber: number,
  position: string,
  widthPercent: number
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('image', image)
  formData.append('page_number', String(pageNumber))
  formData.append('position', position)
  formData.append('width_percent', String(widthPercent))
  const response = await axios.post<Blob>(`${API_BASE_URL}/api/pdf/add-image`, formData, {
    responseType: 'blob',
  })
  return response.data
}

export async function addPageNumbersToPdf(
  file: File,
  position: string,
  fontSize: number,
  startNumber: number,
  excludeFirst: boolean
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('position', position)
  formData.append('font_size', String(fontSize))
  formData.append('start_number', String(startNumber))
  formData.append('exclude_first', String(excludeFirst))
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/add-page-numbers`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export async function addWatermarkToPdf(
  file: File,
  text: string,
  fontSize: number,
  color: string,
  opacity: number,
  angleMode: 'diagonal' | 'horizontal',
  pages: string
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('text', text)
  formData.append('font_size', String(fontSize))
  formData.append('color', color)
  formData.append('opacity', String(opacity))
  formData.append('angle_mode', angleMode)
  if (pages.trim()) formData.append('pages', pages.trim())
  const response = await axios.post<Blob>(
    `${API_BASE_URL}/api/pdf/add-watermark`,
    formData,
    { responseType: 'blob' }
  )
  return response.data
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

export async function extractApiError(
  err: unknown,
  fallback: string
): Promise<string> {
  if (axios.isAxiosError(err)) {
    if (err.response?.data instanceof Blob) {
      try {
        const text = await err.response.data.text()
        const parsed = JSON.parse(text) as { detail?: string }
        return parsed.detail || fallback
      } catch {
        return fallback
      }
    }
    const detail = (err.response?.data as { detail?: string } | undefined)?.detail
    return (
      detail ||
      err.message ||
      'Unable to reach the PDFHub backend server at http://127.0.0.1:8000.'
    )
  }
  return fallback
}
