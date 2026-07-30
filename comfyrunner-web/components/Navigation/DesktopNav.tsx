'use client'

import NavLinks, { NAV_LINKS } from './NavLinks'
import UserMenu from './UserMenu'

interface User {
  id: string
  email: string
  email_verified: boolean
}

interface DesktopNavProps {
  isActive: (path: string) => boolean
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  onLogout: () => void
}

export default function DesktopNav({
  isActive,
  user,
  isAuthenticated,
  isLoading,
  onLogout,
}: DesktopNavProps) {
  return (
    <>
      <NavLinks
        links={NAV_LINKS}
        isActive={isActive}
        className="hidden md:flex items-center space-x-8"
        linkClassName="text-sm font-medium transition-colors"
      />

      <div className="hidden md:flex items-center space-x-4">
        <UserMenu
          user={user}
          isAuthenticated={isAuthenticated}
          isLoading={isLoading}
          onLogout={onLogout}
          variant="desktop"
        />
      </div>
    </>
  )
}
