import { Link } from 'react-router-dom'
import type { ToolItem } from '../data/tools'

interface ToolCardProps {
  tool: ToolItem
}

export function ToolCard({ tool }: ToolCardProps) {
  const Icon = tool.icon

  return (
    <Link
      to={`/${tool.id}`}
      className="group flex flex-col rounded-xl border border-gray-200 bg-white p-6 shadow-xs transition-all duration-200 hover:-translate-y-1 hover:border-red-200 hover:shadow-lg"
    >
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-red-50 text-red-600 transition-colors duration-200 group-hover:bg-red-600 group-hover:text-white">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="text-lg font-semibold text-gray-900 transition-colors group-hover:text-red-600">
        {tool.title}
      </h3>
      <p className="mt-2 text-sm leading-relaxed text-gray-600">
        {tool.description}
      </p>
    </Link>
  )
}
