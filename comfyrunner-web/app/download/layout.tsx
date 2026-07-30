import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Download - ComfyRunner',
  description: 'Download ComfyRunner for Windows, macOS, or Linux. Get started with AI workflow automation in minutes.',
  keywords: ['download', 'ComfyRunner', 'Windows', 'macOS', 'Linux', 'desktop app'],
}

export default function DownloadLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return <>{children}</>
}
