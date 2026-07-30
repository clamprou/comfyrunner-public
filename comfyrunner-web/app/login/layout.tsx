import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Log in - ComfyRunner',
  description: 'Log in to your ComfyRunner account to access your workflows and settings.',
}

export default function LoginLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return <>{children}</>
}
