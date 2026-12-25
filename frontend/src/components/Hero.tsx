export function Hero() {
  return (
    <section
      id="top"
      className="border-b border-gray-100 bg-gradient-to-b from-red-50/60 via-white to-white px-4 py-16 sm:px-6 sm:py-20 lg:px-8"
    >
      <div className="mx-auto max-w-3xl text-center">
        <h1 className="text-4xl font-extrabold tracking-tight text-gray-900 sm:text-5xl">
          All Your PDF Tools in One Place
        </h1>
        <p className="mt-4 text-lg leading-relaxed text-gray-600 sm:text-xl">
          Manage, convert and organize your PDF documents easily with PDFHub.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <a
            href="#organize-pdf"
            className="rounded-lg bg-red-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-red-700 hover:shadow"
          >
            Explore PDF Tools
          </a>
          <a
            href="#convert-pdf"
            className="rounded-lg border border-gray-300 bg-white px-6 py-3 text-sm font-semibold text-gray-700 transition-colors hover:border-red-300 hover:text-red-600"
          >
            Convert Files
          </a>
        </div>
      </div>
    </section>
  )
}
