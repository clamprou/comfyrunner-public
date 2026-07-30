// Password validation hook

import { useState, useCallback } from 'react'
import { validatePassword } from '@/utils/passwordValidation'

export function usePasswordValidation() {
  const [passwordErrors, setPasswordErrors] = useState<string[]>([])

  const validate = useCallback((password: string) => {
    if (password.length > 0) {
      const errors = validatePassword(password)
      setPasswordErrors(errors)
      return errors
    } else {
      setPasswordErrors([])
      return []
    }
  }, [])

  const clearErrors = useCallback(() => {
    setPasswordErrors([])
  }, [])

  return {
    passwordErrors,
    validate,
    clearErrors,
  }
}
