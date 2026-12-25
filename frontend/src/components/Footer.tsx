import { FileText } from 'lucide-react'

const FOOTER_LINKS = [
  { label: 'Organize PDF', href: '#organize-pdf' },
  { label: 'Optimize PDF', href: '#optimize-pdf' },
  { label: 'Convert PDF', href: '#convert-pdf' },
  { label: 'Edit PDF', href: '#edit-pdf' },
  { label: 'Security', href: '#security' },
]

export function Footer() {
  return (
    <footer className="border-t border-gray-200 bg-gray-50">
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-red-600 text-white">
              <FileText className="h-4 w-4" />
            </span>
            <span className="text-lg font-bold tracking-tight text-gray-900">
              PDF<span className="text-red-600">Hub</span>
            </span>
          </div>

          <nav className="flex flex-wrap gap-x-6 gap-y-2">
            {FOOTER_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="text-sm text-gray-600 transition-colors hover:text-red-600"
              >
                {link.label}
              </a>
            ))}
          </nav>
        </div>

        <div className="mt-8 border-t border-gray-200 pt-6 text-center text-xs text-gray-500 sm:text-left">
          &copy; {new Date().getFullYear()} PDFHub – Online PDF Toolkit. All rights reserved.
        </div>
      </div>
    </footer>
  )
}
