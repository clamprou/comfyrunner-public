'use client'

import { Suspense } from 'react'
import { useAuth } from '@/contexts/AuthContext'
import { useAuthRedirect } from '@/hooks/useAuthRedirect'
import LoadingState from '@/components/auth/LoadingState'
import LoginForm from './components/LoginForm'

export default function LoginPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth()
  const { shouldShowContent } = useAuthRedirect({ 
    isAuthenticated, 
    isLoading: authLoading 
  })

  if (authLoading) {
    return <LoadingState />
  }

  if (!shouldShowContent) {
    return null
  }

  return (
    <Suspense fallback={<LoadingState />}>
      <LoginForm />
    </Suspense>
  )
}
