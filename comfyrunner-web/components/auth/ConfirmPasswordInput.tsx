'use client'

interface ConfirmPasswordInputProps {
  password: string
  confirmPassword: string
  passwordMatchError: string | null
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void
  placeholder?: string
  id?: string
  name?: string
  required?: boolean
}

export default function ConfirmPasswordInput({
  password,
  confirmPassword,
  passwordMatchError,
  onChange,
  placeholder = '••••••••',
  id = 'confirmPassword',
  name = 'confirmPassword',
  required = true,
}: ConfirmPasswordInputProps) {
  const getBorderColor = () => {
    if (passwordMatchError) {
      return 'border-red-500 focus:ring-red-500'
    } else if (password.length > 0 && confirmPassword.length > 0 && password === confirmPassword) {
      return 'border-green-500 focus:ring-green-500'
    } else {
      return 'border-gray-700 focus:ring-blue-500'
    }
  }

  const showMatchSuccess = password.length > 0 && confirmPassword.length > 0 && password === confirmPassword && !passwordMatchError

  return (
    <div>
      <input
        type="password"
        id={id}
        name={name}
        value={confirmPassword}
        onChange={onChange}
        required={required}
        className={`w-full px-4 py-3 bg-gray-800 border rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:border-transparent transition-all ${getBorderColor()}`}
        placeholder={placeholder}
      />
      {passwordMatchError && (
        <p className="mt-1 text-xs text-red-400">{passwordMatchError}</p>
      )}
      {showMatchSuccess && (
        <p className="mt-1 text-xs text-green-400 flex items-center gap-1.5">
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
          Passwords match
        </p>
      )}
    </div>
  )
}
