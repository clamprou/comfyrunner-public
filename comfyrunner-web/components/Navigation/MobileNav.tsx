'use client'

import { useState } from 'react'
import NavLinks, { NAV_LINKS } from './NavLinks'
import UserMenu from './UserMenu'

interface User {
  id: string
  email: string
  email_verified: boolean
}

interface MobileNavProps {
  isActive: (path: string) => boolean
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  onLogout: () => void
}

export default function MobileNav({
  isActive,
  user,
  isAuthenticated,
  isLoading,
  onLogout,
}: MobileNavProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const handleLinkClick = () => {
    setMobileMenuOpen(false)
  }

  return (
    <>
      {/* Mobile menu button */}
      <button
        className="md:hidden p-2 rounded-lg text-gray-300 hover:text-white hover:bg-gray-800 transition-colors"
        onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
        aria-label="Toggle menu"
      >
        <svg
          className="w-6 h-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          {mobileMenuOpen ? (
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          ) : (
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 6h16M4 12h16M4 18h16"
            />
          )}
        </svg>
      </button>

      {/* Mobile menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-800 py-4">
          <div className="flex flex-col space-y-4">
            <NavLinks
              links={NAV_LINKS}
              isActive={isActive}
              onLinkClick={handleLinkClick}
              className="flex flex-col space-y-4"
              linkClassName="text-base font-medium transition-colors"
            />
            <div className="pt-4 border-t border-gray-800 flex flex-col space-y-3">
              <UserMenu
                user={user}
                isAuthenticated={isAuthenticated}
                isLoading={isLoading}
                onLogout={onLogout}
                variant="mobile"
                onLinkClick={handleLinkClick}
              />
            </div>
          </div>
        </div>
      )}
    </>
  )
}
