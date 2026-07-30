'use client'

interface ErrorDisplayProps {
  error: string | null
}

export default function ErrorDisplay({ error }: ErrorDisplayProps) {
  if (!error) return null

  return (
    <div className="mb-6 p-4 bg-red-900/20 border border-red-600/30 rounded-lg">
      <p className="text-sm text-red-300">{error}</p>
    </div>
  )
}
