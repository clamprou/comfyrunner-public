import type { Metadata } from 'next'
import './globals.css'
import Header from '@/components/Header'
import Footer from '@/components/Footer'
import { AuthProvider } from '@/contexts/AuthContext'
import { Analytics } from '@vercel/analytics/next'

export const metadata: Metadata = {
  title: 'ComfyRunner - AI Workflow Automation for Everyone',
  description: 'Powerful desktop application for creating and running AI workflows with ComfyUI. Streamline your creative process with intuitive tools.',
  keywords: ['ComfyUI', 'AI workflows', 'image generation', 'video generation', 'desktop app'],
  authors: [{ name: 'ComfyRunner' }],
  icons: { icon: '/comfyrunner.png' },
  openGraph: {
    title: 'ComfyRunner - AI Workflow Automation',
    description: 'Powerful desktop application for creating and running AI workflows with ComfyUI.',
    type: 'website',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="bg-[#0a0a0a] text-white min-h-screen flex flex-col">
        <AuthProvider>
          <Header />
          <main className="flex-grow">
            {children}
          </main>
          <Footer />
        </AuthProvider>
        <Analytics />
      </body>
    </html>
  )
}
