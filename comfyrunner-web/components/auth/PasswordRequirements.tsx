'use client'

import { PASSWORD_REQUIREMENTS, checkPasswordRequirement } from '@/utils/passwordValidation'

interface PasswordRequirementsProps {
  password: string
  passwordErrors: string[]
}

export default function PasswordRequirements({ password, passwordErrors }: PasswordRequirementsProps) {
  if (password.length === 0) {
    return null
  }

  return (
    <div className="mt-2">
      <p className="text-xs font-medium text-gray-400 mb-1">Password must contain:</p>
      <ul className="space-y-0.5">
        {PASSWORD_REQUIREMENTS.map((requirement, index) => {
          const isValid = checkPasswordRequirement(password, requirement)
          const hasError = passwordErrors.includes(requirement.errorMessage)
          
          return (
            <li
              key={index}
              className={`text-xs flex items-center gap-1.5 ${
                isValid ? 'text-green-400' : hasError ? 'text-red-400' : 'text-gray-500'
              }`}
            >
              {isValid ? (
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              ) : (
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              )}
              {requirement.label}
            </li>
          )
        })}
      </ul>
    </div>
  )
}
