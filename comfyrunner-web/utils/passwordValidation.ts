// Password validation rules

export interface PasswordRequirement {
  label: string
  test: (password: string) => boolean
  errorMessage: string
}

export const PASSWORD_REQUIREMENTS: PasswordRequirement[] = [
  {
    label: 'At least 8 characters',
    test: (pwd: string) => pwd.length >= 8,
    errorMessage: 'At least 8 characters',
  },
  {
    label: 'At least one uppercase letter',
    test: (pwd: string) => /[A-Z]/.test(pwd),
    errorMessage: 'At least one uppercase letter',
  },
  {
    label: 'At least one lowercase letter',
    test: (pwd: string) => /[a-z]/.test(pwd),
    errorMessage: 'At least one lowercase letter',
  },
  {
    label: 'At least one number',
    test: (pwd: string) => /[0-9]/.test(pwd),
    errorMessage: 'At least one number',
  },
  {
    label: 'At least one special character',
    test: (pwd: string) => /[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]/.test(pwd),
    errorMessage: 'At least one special character',
  },
]

export function validatePassword(password: string): string[] {
  const errors: string[] = []
  
  for (const requirement of PASSWORD_REQUIREMENTS) {
    if (!requirement.test(password)) {
      errors.push(requirement.errorMessage)
    }
  }
  
  return errors
}

export function checkPasswordRequirement(password: string, requirement: PasswordRequirement): boolean {
  return requirement.test(password)
}
