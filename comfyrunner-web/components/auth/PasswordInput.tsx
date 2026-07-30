'use client'

import PasswordRequirements from './PasswordRequirements'

interface PasswordInputProps {
  password: string
  passwordErrors: string[]
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void
  placeholder?: string
  id?: string
  name?: string
  required?: boolean
}

export default function PasswordInput({
  password,
  passwordErrors,
  onChange,
  placeholder = '••••••••',
  id = 'password',
  name = 'password',
  required = true,
}: PasswordInputProps) {
  const getBorderColor = () => {
    if (passwordErrors.length > 0 && password.length > 0) {
      return 'border-red-500 focus:ring-red-500'
    } else if (password.length > 0 && passwordErrors.length === 0) {
      return 'border-green-500 focus:ring-green-500'
    } else {
      return 'border-gray-700 focus:ring-blue-500'
    }
  }

  return (
    <div>
      <input
        type="password"
        id={id}
        name={name}
        value={password}
        onChange={onChange}
        required={required}
        className={`w-full px-4 py-3 bg-gray-800 border rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:border-transparent transition-all ${getBorderColor()}`}
        placeholder={placeholder}
      />
      <PasswordRequirements password={password} passwordErrors={passwordErrors} />
    </div>
  )
}
