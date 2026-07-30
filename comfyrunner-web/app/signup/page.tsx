'use client'

import { useAuth } from '@/contexts/AuthContext'
import { useAuthRedirect } from '@/hooks/useAuthRedirect'
import LoadingState from '@/components/auth/LoadingState'
import SignupForm from './components/SignupForm'

export default function SignupPage() {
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

  return <SignupForm />
}
