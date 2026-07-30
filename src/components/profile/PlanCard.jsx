/**
 * PlanCard
 * 
 * Displays a subscription plan card with pricing, features, and upgrade button.
 */

import React from 'react'
import { Zap, Crown } from 'lucide-react'

const PLAN_CONFIG = {
  basic: {
    name: 'Basic',
    price: '€5.99',
    icon: Zap,
    iconColor: 'text-blue-400',
    borderColor: 'border-blue-500',
    ringColor: 'ring-blue-500/20',
    badgeColor: 'bg-blue-600/20 text-blue-400',
    buttonColor: 'bg-blue-600 hover:bg-blue-700',
    executions: '500 executions/month',
    features: ['500 executions/month', 'All AI features'],
  },
  plus: {
    name: 'Plus',
    price: '€14.99',
    icon: Crown,
    iconColor: 'text-purple-400',
    borderColor: 'border-purple-500',
    ringColor: 'ring-purple-500/20',
    badgeColor: 'bg-purple-600/20 text-purple-400',
    buttonColor: 'bg-purple-600 hover:bg-purple-700',
    executions: '2000 executions/month',
    features: ['2000 executions/month', 'All AI features', 'More features coming soon'],
    popular: true,
  },
  pro: {
    name: 'Pro',
    price: '€29.99',
    icon: Crown,
    iconColor: 'text-yellow-400',
    borderColor: 'border-yellow-500',
    ringColor: 'ring-yellow-500/20',
    badgeColor: 'bg-yellow-600/20 text-yellow-400',
    buttonColor: 'bg-yellow-600 hover:bg-yellow-700',
    executions: '5000 executions/month',
    features: ['5000 executions/month', 'All AI features', 'Priority support', 'More + extra features coming soon'],
  },
}

export default function PlanCard({
  plan,
  currentPlan,
  isCreatingCheckout,
  onUpgrade,
  getPlanLevel,
  isPlanBigger,
}) {
  const config = PLAN_CONFIG[plan]
  if (!config) return null

  const Icon = config.icon
  const isCurrentPlan = currentPlan === plan
  const isBigger = isPlanBigger(plan, currentPlan)

  return (
    <div
      className={`bg-gray-800 border rounded-lg p-4 flex flex-col ${
        isCurrentPlan ? `${config.borderColor} ring-2 ${config.ringColor}` : 'border-gray-700'
      }`}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <Icon className={`h-4 w-4 ${config.iconColor}`} />
          <h4 className="font-semibold text-gray-200">{config.name}</h4>
          {isCurrentPlan && (
            <span className={`px-2 py-0.5 ${config.badgeColor} rounded-full text-xs`}>
              Current
            </span>
          )}
          {!isCurrentPlan && config.popular && (
            <span className={`px-2 py-0.5 ${config.badgeColor} rounded-full text-xs`}>
              Popular
            </span>
          )}
        </div>
      </div>
      <div className="mb-2">
        <span className="text-xl font-bold text-gray-100">{config.price}</span>
        <span className="text-xs text-gray-400">/month</span>
      </div>
      <div className="space-y-1.5 mb-3">
        {config.features.map((feature, idx) => (
          <div key={idx} className="flex items-center gap-2 text-sm text-gray-300">
            <svg
              className="h-4 w-4 text-green-400 flex-shrink-0"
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
            <span>{feature}</span>
          </div>
        ))}
      </div>
      {isBigger ? (
        <button
          onClick={() => onUpgrade(plan)}
          disabled={isCreatingCheckout}
          className={`w-full px-4 py-2 ${config.buttonColor} text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed mt-auto`}
        >
          {isCreatingCheckout ? 'Processing...' : `Upgrade to ${config.name}`}
        </button>
      ) : (
        <button
          disabled
          className="w-full px-4 py-2 bg-gray-700 text-gray-500 rounded-lg font-medium cursor-not-allowed mt-auto"
          title="Cannot downgrade to a smaller plan"
        >
          {isCurrentPlan ? 'Current plan' : 'Current Plan Higher'}
        </button>
      )}
    </div>
  )
}
