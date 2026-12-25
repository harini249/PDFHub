import type { LucideIcon } from 'lucide-react'
import {
  ArrowUpDown,
  FileImage,
  FileMinus,
  FileOutput,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  Hash,
  Image,
  ImagePlus,
  Lock,
  Merge,
  Minimize2,
  RotateCw,
  Scissors,
  Stamp,
  Type,
  Unlock,
} from 'lucide-react'

export interface ToolItem {
  id: string
  title: string
  description: string
  icon: LucideIcon
}

export interface ToolCategory {
  id: string
  title: string
  subtitle: string
  tools: ToolItem[]
}

export const TOOL_CATEGORIES: ToolCategory[] = [
  {
    id: 'organize-pdf',
    title: 'Organize PDF',
    subtitle: 'Combine, split, reorder, and manage your PDF pages effortlessly.',
    tools: [
      {
        id: 'merge-pdf',
        title: 'Merge PDF',
        description: 'Combine multiple PDF files into a single document in your preferred order.',
        icon: Merge,
      },
      {
        id: 'split-pdf',
        title: 'Split PDF',
        description: 'Separate one PDF into multiple files by page ranges or individual pages.',
        icon: Scissors,
      },
      {
        id: 'extract-pages',
        title: 'Extract Pages',
        description: 'Pull out specific pages from your PDF to create a new document.',
        icon: FileOutput,
      },
      {
        id: 'remove-pages',
        title: 'Remove Pages',
        description: 'Delete unwanted pages from your PDF document in seconds.',
        icon: FileMinus,
      },
      {
        id: 'reorder-pdf',
        title: 'Reorder PDF',
        description: 'Rearrange PDF pages into the exact sequence you need.',
        icon: ArrowUpDown,
      },
      {
        id: 'rotate-pdf',
        title: 'Rotate PDF',
        description: 'Rotate individual or all PDF pages to the right orientation.',
        icon: RotateCw,
      },
    ],
  },
  {
    id: 'optimize-pdf',
    title: 'Optimize PDF',
    subtitle: 'Reduce file size while preserving document clarity.',
    tools: [
      {
        id: 'compress-pdf',
        title: 'Compress PDF',
        description: 'Shrink your PDF file size for faster sharing and easier storage.',
        icon: Minimize2,
      },
    ],
  },
  {
    id: 'convert-pdf',
    title: 'Convert PDF',
    subtitle: 'Convert images and office documents to and from PDF.',
    tools: [
      {
        id: 'jpg-to-pdf',
        title: 'JPG to PDF',
        description: 'Convert JPG images into a clean, shareable PDF document.',
        icon: FileImage,
      },
      {
        id: 'png-to-pdf',
        title: 'PNG to PDF',
        description: 'Turn PNG images into high-quality PDF files in one click.',
        icon: Image,
      },
      {
        id: 'word-to-pdf',
        title: 'Word to PDF',
        description: 'Convert DOC and DOCX documents into universally readable PDFs.',
        icon: FileText,
      },
      {
        id: 'excel-to-pdf',
        title: 'Excel to PDF',
        description: 'Transform Excel spreadsheets into cleanly formatted PDF pages.',
        icon: FileSpreadsheet,
      },
      {
        id: 'pdf-to-word',
        title: 'PDF to Word',
        description: 'Convert PDF files into editable Word documents accurately.',
        icon: FilePlus2,
      },
      {
        id: 'pdf-to-jpg',
        title: 'PDF to JPG',
        description: 'Extract PDF pages as high-resolution JPG images.',
        icon: FileImage,
      },
    ],
  },
  {
    id: 'edit-pdf',
    title: 'Edit PDF',
    subtitle: 'Add text, images, page numbers, and watermarks to your PDFs.',
    tools: [
      {
        id: 'add-text',
        title: 'Add Text',
        description: 'Insert custom text boxes and annotations anywhere on your PDF.',
        icon: Type,
      },
      {
        id: 'add-image',
        title: 'Add Image',
        description: 'Place logos, signatures, or photos directly onto PDF pages.',
        icon: ImagePlus,
      },
      {
        id: 'add-page-numbers',
        title: 'Add Page Numbers',
        description: 'Number your PDF pages automatically with custom positioning.',
        icon: Hash,
      },
      {
        id: 'add-watermark',
        title: 'Add Watermark',
        description: 'Stamp text or image watermarks to protect your documents.',
        icon: Stamp,
      },
    ],
  },
  {
    id: 'security',
    title: 'Security',
    subtitle: 'Keep your sensitive PDF files safe and accessible.',
    tools: [
      {
        id: 'protect-pdf',
        title: 'Protect PDF',
        description: 'Encrypt your PDF with a strong password to restrict access.',
        icon: Lock,
      },
      {
        id: 'unlock-pdf',
        title: 'Unlock PDF',
        description: 'Remove password protection from PDFs you own.',
        icon: Unlock,
      },
    ],
  },
]
