'use client'

import Link from 'next/link'

interface User {
  id: string
  email: string
  email_verified: boolean
}

interface UserMenuProps {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  onLogout: () => void
  variant?: 'desktop' | 'mobile'
  onLinkClick?: () => void
}

export default function UserMenu({ 
  user, 
  isAuthenticated, 
  isLoading, 
  onLogout,
  variant = 'desktop',
  onLinkClick
}: UserMenuProps) {
  if (isLoading) {
    return variant === 'desktop' ? (
      <div className="w-8 h-8 border-2 border-gray-600 border-t-blue-500 rounded-full animate-spin"></div>
    ) : (
      <div className="w-6 h-6 border-2 border-gray-600 border-t-blue-500 rounded-full animate-spin mx-auto"></div>
    )
  }

  if (isAuthenticated && user) {
    return (
      <div className={variant === 'desktop' ? 'flex items-center space-x-3' : 'flex flex-col space-y-3'}>
        <Link
          href="/profile"
          className={variant === 'desktop' 
            ? 'flex items-center space-x-2 hover:opacity-80 transition-opacity'
            : 'flex items-center space-x-2 px-2 hover:opacity-80 transition-opacity'
          }
          onClick={onLinkClick}
        >
          <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
            <span className="text-white font-semibold text-sm">
              {user.email.charAt(0).toUpperCase()}
            </span>
          </div>
          <span className={`text-sm text-gray-300 ${variant === 'desktop' ? 'hidden lg:block max-w-[150px] truncate' : 'truncate flex-1'}`}>
            {user.email}
          </span>
        </Link>
        <button
          onClick={() => {
            onLogout()
            onLinkClick?.()
          }}
          className={variant === 'desktop'
            ? 'text-sm font-medium text-gray-300 hover:text-white transition-colors'
            : 'text-base font-medium text-gray-300 hover:text-white transition-colors text-left px-2'
          }
        >
          Log out
        </button>
      </div>
    )
  }

  return (
    <>
      <Link
        href="/login"
        className={variant === 'desktop'
          ? 'text-sm font-medium text-gray-300 hover:text-white transition-colors'
          : 'text-base font-medium text-gray-300 hover:text-white transition-colors'
        }
        onClick={onLinkClick}
      >
        Log in
      </Link>
      <Link
        href="/signup"
        className={variant === 'desktop'
          ? 'px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors'
          : 'px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-base font-medium rounded-lg transition-colors text-center'
        }
        onClick={onLinkClick}
      >
        Sign up
      </Link>
    </>
  )
}
