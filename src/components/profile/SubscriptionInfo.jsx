/**
 * SubscriptionInfo
 * 
 * Displays subscription status, current plan, usage, and available plan cards.
 */

import React from 'react'
import { CreditCard, Zap, Crown } from 'lucide-react'
import { PlanCard } from './index.js'

const getPlanIcon = (plan) => {
  if (!plan || plan === 'trial') return null
  switch (plan) {
    case 'basic':
      return <Zap className="h-4 w-4 text-blue-400" />
    case 'plus':
      return <Crown className="h-4 w-4 text-purple-400" />
    case 'pro':
      return <Crown className="h-4 w-4 text-yellow-400" />
    default:
      return null
  }
}

const getPlanName = (plan) => {
  if (!plan || plan === 'trial') return 'Free Trial'
  return plan.charAt(0).toUpperCase() + plan.slice(1)
}

const getUsageText = (usage) => {
  if (!usage) return 'N/A'
  if (usage.type === 'trial') {
    return `${usage.used}/${usage.limit} executions`
  } else if (usage.type === 'monthly') {
    return `${usage.used}/${usage.limit} executions`
  } else {
    return `${usage.used} executions`
  }
}

const getPlanLevel = (plan, planOrder) => {
  if (!plan || plan === 'trial') return 0
  return planOrder[plan] || 0
}

const isPlanBigger = (plan1, plan2, planOrder) => {
  return getPlanLevel(plan1, planOrder) > getPlanLevel(plan2, planOrder)
}

export default function SubscriptionInfo({
  subscriptionStatus,
  isCreatingCheckout,
  isCreatingPortal,
  onUpgrade,
  onManageSubscription,
}) {
  const planOrder = { trial: 0, basic: 1, plus: 2, pro: 3 }

  if (!subscriptionStatus) {
    return (
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-4">
          <CreditCard className="h-5 w-5 text-gray-400" />
          <h3 className="text-lg font-semibold text-gray-200">Subscription</h3>
        </div>
        <div className="text-sm text-gray-400">Loading subscription information...</div>
      </div>
    )
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <div className="flex items-center gap-3 mb-4">
        <CreditCard className="h-5 w-5 text-gray-400" />
        <h3 className="text-lg font-semibold text-gray-200">Subscription</h3>
      </div>

      <div className="space-y-4">
        {/* Current Plan */}
        <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-400">Current Plan</span>
            <div className="flex items-center gap-3">
              {subscriptionStatus.subscription_plan && (
                <div className="relative group">
                  <button
                    type="button"
                    onClick={onManageSubscription}
                    disabled={isCreatingPortal}
                    className="px-3 py-1.5 text-sm text-gray-300 hover:text-gray-100 border border-gray-600 hover:border-gray-500 rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {isCreatingPortal ? 'Opening…' : 'Manage subscription'}
                  </button>
                  <div className="absolute right-0 top-full mt-2 w-64 p-2 bg-gray-900 border border-gray-700 rounded-lg shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-10 pointer-events-none">
                    <p className="text-xs text-gray-400">
                      Opens Stripe Customer Portal where you can cancel, reactivate, update payment methods, and view invoices.
                    </p>
                  </div>
                </div>
              )}
              <div className="flex items-center gap-2">
                {getPlanIcon(subscriptionStatus.subscription_plan)}
                <span className="text-sm font-medium text-gray-200">
                  {getPlanName(subscriptionStatus.subscription_plan)}
                </span>
                {subscriptionStatus.subscription_plan && (
                  <span className="px-2 py-0.5 bg-blue-600/20 text-blue-400 rounded-full text-xs font-medium">
                    Active
                  </span>
                )}
              </div>
            </div>
          </div>
          {(subscriptionStatus.is_subscription_cancelling && subscriptionStatus.cancel_at) ||
          subscriptionStatus.current_period_end ? (
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-400">
                {subscriptionStatus.is_subscription_cancelling ? 'Access ends on' : 'Next billing date'}
              </span>
              <span className="text-sm font-medium text-gray-200">
                {subscriptionStatus.is_subscription_cancelling && subscriptionStatus.cancel_at
                  ? new Date(subscriptionStatus.cancel_at).toLocaleDateString('en-US', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })
                  : subscriptionStatus.current_period_end
                  ? new Date(subscriptionStatus.current_period_end).toLocaleDateString('en-US', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })
                  : null}
              </span>
            </div>
          ) : null}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-400">Usage</span>
              <span className="text-sm font-medium text-gray-200">
                {getUsageText(subscriptionStatus.usage)}
              </span>
            </div>
            {subscriptionStatus?.usage &&
              (subscriptionStatus.usage.type === 'trial' ||
                subscriptionStatus.usage.type === 'monthly') && (
                <div className="w-full h-1.5 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-500 transition-all duration-300"
                    style={{
                      width: `${Math.min(
                        (subscriptionStatus.usage.used / subscriptionStatus.usage.limit) * 100,
                        100
                      )}%`,
                    }}
                  />
                </div>
              )}
          </div>
        </div>

        {/* All Plans */}
        <div className="mt-6">
          <h4 className="text-sm font-semibold text-gray-300 mb-4">Available Plans</h4>
          <div className="grid md:grid-cols-3 gap-4">
            {['basic', 'plus', 'pro'].map((plan) => (
              <PlanCard
                key={plan}
                plan={plan}
                currentPlan={subscriptionStatus.subscription_plan || 'trial'}
                isCreatingCheckout={isCreatingCheckout}
                onUpgrade={onUpgrade}
                getPlanLevel={(p) => getPlanLevel(p, planOrder)}
                isPlanBigger={(p1, p2) => isPlanBigger(p1, p2, planOrder)}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
