import Link from 'next/link'
import { ReactNode } from 'react'

interface PricingCardProps {
  name: string
  price: string
  description: string
  features: string[]
  highlighted?: boolean
  ctaText?: string
  ctaHref?: string
  icon?: ReactNode
  planType?: 'basic' | 'plus' | 'pro'
  disabled?: boolean
  onClick?: () => void
  showCurrentBadge?: boolean
}

export default function PricingCard({
  name,
  price,
  description,
  features,
  highlighted = false,
  ctaText = 'Get Started',
  ctaHref = '/signup',
  icon,
  planType,
  disabled = false,
  onClick,
  showCurrentBadge = false,
}: PricingCardProps) {
  // Determine colors based on plan type
  const getPlanColors = () => {
    switch (planType) {
      case 'basic':
        return {
          border: highlighted ? 'border-blue-500 ring-2 ring-blue-500/20' : 'border-blue-500/30',
          button: 'bg-blue-600 hover:bg-blue-700 text-white',
          badge: 'bg-blue-600',
        }
      case 'plus':
        return {
          border: highlighted ? 'border-purple-500 ring-2 ring-purple-500/20' : 'border-purple-500/30',
          button: 'bg-purple-600 hover:bg-purple-700 text-white',
          badge: 'bg-purple-600',
        }
      case 'pro':
        return {
          border: highlighted ? 'border-yellow-500 ring-2 ring-yellow-500/20' : 'border-yellow-500/30',
          button: 'bg-yellow-600 hover:bg-yellow-700 text-white',
          badge: 'bg-yellow-600',
        }
      default:
        return {
          border: highlighted ? 'border-blue-500 ring-2 ring-blue-500/20' : 'border-gray-800',
          button: 'bg-blue-600 hover:bg-blue-700 text-white',
          badge: 'bg-blue-600',
        }
    }
  }

  const colors = getPlanColors()
  // If showCurrentBadge is true, treat as highlighted for border styling
  const isHighlighted = highlighted || showCurrentBadge

  return (
    <div
      className={`relative rounded-2xl border p-8 ${
        isHighlighted
          ? `${colors.border} bg-gray-900/50 scale-105`
          : `${colors.border} bg-gray-900/30`
      } transition-all duration-300 hover:scale-[1.02]`}
    >
      {highlighted && !showCurrentBadge && (
        <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
          <span className={`${colors.badge} text-white text-xs font-semibold px-3 py-1 rounded-full`}>
            Most Popular
          </span>
        </div>
      )}

      {showCurrentBadge && (
        <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
          <span className={`${colors.badge} text-white text-xs font-semibold px-3 py-1 rounded-full`}>
            Current
          </span>
        </div>
      )}

      {icon && <div className="mb-4">{icon}</div>}

      <h3 className="text-2xl font-bold mb-2">{name}</h3>
      <p className="text-gray-400 mb-6">{description}</p>

      <div className="mb-6">
        <span className="text-4xl font-bold">{price}</span>
        <span className="text-gray-400 ml-2">/month</span>
      </div>

      {disabled ? (
        <button
          disabled
          className="w-full mb-8 font-medium rounded-lg transition-all duration-200 px-6 py-3 text-base bg-gray-700 text-gray-500 cursor-not-allowed"
        >
          {ctaText}
        </button>
      ) : ctaHref && !onClick ? (
        <Link
          href={ctaHref}
          className={`w-full mb-8 font-medium rounded-lg transition-all duration-200 inline-flex items-center justify-center px-6 py-3 text-base ${colors.button}`}
        >
          {ctaText}
        </Link>
      ) : (
        <button
          onClick={onClick}
          className={`w-full mb-8 font-medium rounded-lg transition-all duration-200 px-6 py-3 text-base ${colors.button}`}
        >
          {ctaText}
        </button>
      )}

      <ul className="space-y-3">
        {features.map((feature, index) => (
          <li key={index} className="flex items-start">
            <svg
              className="w-5 h-5 text-green-500 mr-2 flex-shrink-0 mt-0.5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
            <span className="text-gray-300 text-sm">{feature}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
