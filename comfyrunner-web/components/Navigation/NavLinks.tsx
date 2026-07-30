'use client'

import Link from 'next/link'

interface NavLink {
  href: string
  label: string
}

interface NavLinksProps {
  links: NavLink[]
  isActive: (path: string) => boolean
  onLinkClick?: () => void
  className?: string
  linkClassName?: string
}

export default function NavLinks({ 
  links, 
  isActive, 
  onLinkClick,
  className = '',
  linkClassName = ''
}: NavLinksProps) {
  return (
    <div className={className}>
      {links.map((link) => (
        <Link
          key={link.href}
          href={link.href}
          className={`${linkClassName} ${
            isActive(link.href) ? 'text-blue-400' : 'text-gray-300 hover:text-white'
          }`}
          onClick={onLinkClick}
        >
          {link.label}
        </Link>
      ))}
    </div>
  )
}

export const NAV_LINKS: NavLink[] = [
  { href: '/', label: 'Home' },
  { href: '/pricing', label: 'Pricing' },
  { href: '/download', label: 'Download' },
]
