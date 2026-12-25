import type { ToolCategory } from '../data/tools'
import { ToolCard } from './ToolCard'

interface ToolSectionProps {
  category: ToolCategory
}

export function ToolSection({ category }: ToolSectionProps) {
  return (
    <section
      id={category.id}
      className="scroll-mt-20 py-10 sm:py-12"
    >
      <div className="mb-6">
        <h2 className="text-2xl font-bold tracking-tight text-gray-900 sm:text-3xl">
          {category.title}
        </h2>
        <p className="mt-1.5 text-sm text-gray-600 sm:text-base">
          {category.subtitle}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {category.tools.map((tool) => (
          <ToolCard key={tool.id} tool={tool} />
        ))}
      </div>
    </section>
  )
}
