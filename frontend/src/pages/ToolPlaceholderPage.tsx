import { ArrowLeft, Clock } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import type { ToolItem } from '../data/tools'

interface ToolPlaceholderPageProps {
  tool: ToolItem
}

export function ToolPlaceholderPage({ tool }: ToolPlaceholderPageProps) {
  const Icon = tool.icon

  return (
    <div className="flex min-h-screen flex-col bg-white text-gray-900">
      <Navbar />
      <main className="flex flex-1 items-center justify-center px-4 py-16 sm:px-6 lg:px-8">
        <div className="w-full max-w-lg rounded-2xl border border-gray-200 bg-white p-8 text-center shadow-sm sm:p-10">
          <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-red-50 text-red-600">
            <Icon className="h-8 w-8" />
          </div>

          <span className="inline-flex items-center gap-1.5 rounded-full bg-red-50 px-3 py-1 text-xs font-semibold text-red-600">
            <Clock className="h-3.5 w-3.5" />
            Coming Soon
          </span>

          <h1 className="mt-4 text-3xl font-bold tracking-tight text-gray-900">
            {tool.title}
          </h1>

          <p className="mt-3 text-base leading-relaxed text-gray-600">
            {tool.description}
          </p>

          <p className="mt-4 text-sm text-gray-500">
            This tool is currently under development and will be available soon.
          </p>

          <div className="mt-8">
            <Link
              to="/"
              className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-red-700"
            >
              <ArrowLeft className="h-4 w-4" />
              Back to Home
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  )
}
