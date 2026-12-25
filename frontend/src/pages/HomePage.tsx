import { Footer } from '../components/Footer'
import { Hero } from '../components/Hero'
import { Navbar } from '../components/Navbar'
import { ToolSection } from '../components/ToolSection'
import { TOOL_CATEGORIES } from '../data/tools'

export function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-gray-900">
      <Navbar />
      <main className="flex-1">
        <Hero />
        <div className="mx-auto max-w-7xl divide-y divide-gray-100 px-4 py-6 sm:px-6 lg:px-8">
          {TOOL_CATEGORIES.map((category) => (
            <ToolSection key={category.id} category={category} />
          ))}
        </div>
      </main>
      <Footer />
    </div>
  )
}
