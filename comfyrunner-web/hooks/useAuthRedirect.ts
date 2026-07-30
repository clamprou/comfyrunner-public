// Shared hook for authentication redirect logic
// Used by login and signup pages

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

interface UseAuthRedirectOptions {
  isAuthenticated: boolean
  isLoading: boolean
  redirectTo?: string
}

export function useAuthRedirect({ 
  isAuthenticated, 
  isLoading, 
  redirectTo = '/' 
}: UseAuthRedirectOptions) {
  const router = useRouter()

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.push(redirectTo)
    }
  }, [isAuthenticated, isLoading, router, redirectTo])

  return {
    shouldShowContent: !isLoading && !isAuthenticated,
    isLoading,
  }
}
