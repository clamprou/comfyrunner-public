// Signup form state management hook

import { useState, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { register } from '@/lib/api'
import { validatePassword } from '@/utils/passwordValidation'

export function useSignupForm() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [passwordErrors, setPasswordErrors] = useState<string[]>([])
  const [passwordMatchError, setPasswordMatchError] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [termsAccepted, setTermsAccepted] = useState(false)

  const handlePasswordChange = useCallback((newPassword: string) => {
    setPassword(newPassword)
    
    // Validate password as user types
    if (newPassword.length > 0) {
      setPasswordErrors(validatePassword(newPassword))
    } else {
      setPasswordErrors([])
    }
    
    // Update password match error only if both fields have content
    if (newPassword.length > 0 && confirmPassword.length > 0) {
      if (newPassword === confirmPassword) {
        setPasswordMatchError(null)
        // Clear any submission error if passwords now match
        if (error === 'Please ensure passwords match') {
          setError(null)
        }
      } else {
        setPasswordMatchError('Passwords do not match')
      }
    } else {
      setPasswordMatchError(null)
    }
  }, [confirmPassword, error])

  const handleConfirmPasswordChange = useCallback((newConfirmPassword: string) => {
    setConfirmPassword(newConfirmPassword)
    
    // Only show password match error if both fields have content AND they don't match
    if (password.length > 0 && newConfirmPassword.length > 0) {
      if (password === newConfirmPassword) {
        setPasswordMatchError(null)
        // Clear any submission error if passwords now match
        if (error === 'Please ensure passwords match') {
          setError(null)
        }
      } else {
        setPasswordMatchError('Passwords do not match')
      }
    } else {
      setPasswordMatchError(null)
    }
  }, [password, error])

  const isFormValid = useCallback(() => {
    const pwdErrors = validatePassword(password)
    const passwordsMatch = password === confirmPassword && password.length > 0 && confirmPassword.length > 0
    const passwordIsValid = pwdErrors.length === 0 && password.length > 0
    
    return passwordIsValid && passwordsMatch && email.length > 0
  }, [email, password, confirmPassword])

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(false)

    // Validate password
    const pwdErrors = validatePassword(password)
    if (pwdErrors.length > 0) {
      setPasswordErrors(pwdErrors)
      setError('Please fix the password requirements below')
      return
    }

    // Check password match
    if (password !== confirmPassword || password.length === 0 || confirmPassword.length === 0) {
      setPasswordMatchError('Passwords do not match')
      setError('Please ensure passwords match')
      return
    }

    // Check terms acceptance
    if (!termsAccepted) {
      setError('You must accept the Terms of Service and Privacy Policy to create an account')
      return
    }

    setIsLoading(true)
    setPasswordErrors([])
    setPasswordMatchError(null)

    try {
      await register({ 
        email, 
        password, 
        terms_accepted: true, 
        privacy_accepted: true 
      })
      setSuccess(true)
      // Clear form fields
      setEmail('')
      setPassword('')
      setConfirmPassword('')
      setPasswordErrors([])
      setPasswordMatchError(null)
      // Don't redirect - let user see the success message
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setIsLoading(false)
    }
  }, [email, password, confirmPassword, termsAccepted])

  return {
    email,
    setEmail,
    password,
    confirmPassword,
    passwordErrors,
    passwordMatchError,
    error,
    setError,
    success,
    isLoading,
    termsAccepted,
    setTermsAccepted,
    handlePasswordChange,
    handleConfirmPasswordChange,
    isFormValid,
    handleSubmit,
  }
}
