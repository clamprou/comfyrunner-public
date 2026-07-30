'use client'

import Link from 'next/link'
import Button from '@/components/Button'
import GoogleOAuthButton from '@/components/auth/GoogleOAuthButton'
import PasswordInput from '@/components/auth/PasswordInput'
import ConfirmPasswordInput from '@/components/auth/ConfirmPasswordInput'
import { useSignupForm } from '@/hooks/useSignupForm'

export default function SignupForm() {
  const {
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
  } = useSignupForm()

  return (
    <div className="min-h-screen py-20 flex items-center justify-center">
      <div className="w-full max-w-md px-4">
        <div className="text-center mb-8">
          <h1 className="text-3xl md:text-4xl font-bold mb-2">Create your account</h1>
          <p className="text-gray-400">Start building AI workflows in minutes</p>
        </div>

        <div className="bg-gray-900/30 border border-gray-800 rounded-2xl p-8">
          {error && (
            <div className="mb-6 p-4 bg-red-900/20 border border-red-600/30 rounded-lg">
              <p className="text-sm text-red-300">{error}</p>
            </div>
          )}

          {success && (
            <div className="mb-6 p-4 bg-green-900/20 border border-green-600/30 rounded-lg">
              <div className="flex items-start gap-2">
                <svg className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <p className="text-sm font-semibold text-green-300 mb-1">Registration Successful!</p>
                  <p className="text-sm text-green-200">
                    We've sent a confirmation email to your inbox. Please check your email and click the verification link to activate your account.
                  </p>
                  <p className="text-xs text-green-300/80 mt-2">
                    Once verified, you can{' '}
                    <Link href="/login" className="underline hover:text-green-100">
                      log in here
                    </Link>
                    .
                  </p>
                </div>
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-gray-300 mb-2">
                Email address
              </label>
              <input
                type="email"
                id="email"
                name="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full px-4 py-3 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                placeholder="you@example.com"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-gray-300 mb-2">
                Password
              </label>
              <PasswordInput
                password={password}
                passwordErrors={passwordErrors}
                onChange={(e) => handlePasswordChange(e.target.value)}
              />
            </div>

            <div>
              <label htmlFor="confirmPassword" className="block text-sm font-medium text-gray-300 mb-2">
                Confirm Password
              </label>
              <ConfirmPasswordInput
                password={password}
                confirmPassword={confirmPassword}
                passwordMatchError={passwordMatchError}
                onChange={(e) => handleConfirmPasswordChange(e.target.value)}
              />
            </div>

            <div className="flex items-start">
              <input
                id="terms"
                name="terms"
                type="checkbox"
                required
                checked={termsAccepted}
                onChange={(e) => setTermsAccepted(e.target.checked)}
                className="h-4 w-4 mt-1 text-blue-600 focus:ring-blue-500 border-gray-700 rounded bg-gray-800"
              />
              <label htmlFor="terms" className="ml-2 block text-sm text-gray-300">
                I agree to the{' '}
                <Link href="/terms" className="text-blue-400 hover:text-blue-300" target="_blank" rel="noopener noreferrer">
                  Terms of Service
                </Link>{' '}
                and{' '}
                <Link href="/privacy" className="text-blue-400 hover:text-blue-300" target="_blank" rel="noopener noreferrer">
                  Privacy Policy
                </Link>
              </label>
            </div>

            <Button 
              type="submit" 
              variant="primary" 
              size="md" 
              className="w-full"
              onClick={undefined}
              disabled={!isFormValid() || isLoading}
            >
              {isLoading ? 'Creating account...' : 'Create account'}
            </Button>
          </form>

          <div className="mt-6 text-center">
            <p className="text-sm text-gray-400">
              Already have an account?{' '}
              <Link href="/login" className="text-blue-400 hover:text-blue-300 font-medium">
                Log in
              </Link>
            </p>
          </div>

          <div className="mt-6">
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-700"></div>
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-2 bg-gray-900 text-gray-400">Or continue with</span>
              </div>
            </div>

            <div className="mt-6">
              <GoogleOAuthButton 
                onError={setError}
                disabled={isLoading}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
