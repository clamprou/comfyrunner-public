import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Sign up - ComfyRunner',
  description: 'Create your ComfyRunner account and start building AI workflows today.',
}

export default function SignupLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return <>{children}</>
}
