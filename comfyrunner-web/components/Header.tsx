'use client'

import { usePathname } from 'next/navigation'
import { useAuth } from '@/contexts/AuthContext'
import Logo from './Navigation/Logo'
import DesktopNav from './Navigation/DesktopNav'
import MobileNav from './Navigation/MobileNav'

export default function Header() {
  const pathname = usePathname()
  const { user, isAuthenticated, logout, isLoading } = useAuth()

  const isActive = (path: string) => pathname === path

  const handleLogout = () => {
    logout()
    // Optionally redirect to home
    window.location.href = '/'
  }

  return (
    <header className="border-b border-gray-800 bg-[#0a0a0a]/80 backdrop-blur-sm sticky top-0 z-50">
      <nav className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <Logo />

          <DesktopNav
            isActive={isActive}
            user={user}
            isAuthenticated={isAuthenticated}
            isLoading={isLoading}
            onLogout={handleLogout}
          />

          <MobileNav
            isActive={isActive}
            user={user}
            isAuthenticated={isAuthenticated}
            isLoading={isLoading}
            onLogout={handleLogout}
          />
        </div>
      </nav>
    </header>
  )
}
