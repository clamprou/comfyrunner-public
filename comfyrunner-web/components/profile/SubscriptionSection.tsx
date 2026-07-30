import { SubscriptionStatus } from '@/lib/api'
import { getPlanIcon, getPlanName, getUsageText } from '@/utils/planUtils'
import PlanCard from './PlanCard'

interface SubscriptionSectionProps {
  subscriptionStatus: SubscriptionStatus | null
  isCreatingCheckout: boolean
  isCreatingPortal: boolean
  onUpgradeClick: (plan: 'basic' | 'plus' | 'pro') => void
  onManageSubscription: () => void
}

export default function SubscriptionSection({
  subscriptionStatus,
  isCreatingCheckout,
  isCreatingPortal,
  onUpgradeClick,
  onManageSubscription,
}: SubscriptionSectionProps) {
  return (
    <div className="bg-gray-900/30 border border-gray-800 rounded-2xl p-6">
      <div className="flex items-center gap-3 mb-4">
        <svg className="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
        </svg>
        <h3 className="text-lg font-semibold text-gray-200">Subscription</h3>
      </div>
      {subscriptionStatus ? (
        <div className="space-y-4">
          {/* Current Plan */}
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4">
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
            {(subscriptionStatus.is_subscription_cancelling && subscriptionStatus.cancel_at) || subscriptionStatus.current_period_end ? (
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-400">
                  {subscriptionStatus.is_subscription_cancelling ? 'Access ends on' : 'Next billing date'}
                </span>
                <span className="text-sm font-medium text-gray-200">
                  {subscriptionStatus.is_subscription_cancelling && subscriptionStatus.cancel_at
                    ? new Date(subscriptionStatus.cancel_at).toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'long',
                        day: 'numeric'
                      })
                    : subscriptionStatus.current_period_end
                    ? new Date(subscriptionStatus.current_period_end).toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'long',
                        day: 'numeric'
                      })
                    : null}
                </span>
              </div>
            ) : null}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">Usage</span>
                <span className="text-sm font-medium text-gray-200">{getUsageText(subscriptionStatus.usage)}</span>
              </div>
              {subscriptionStatus?.usage && (subscriptionStatus.usage.type === 'trial' || subscriptionStatus.usage.type === 'monthly') && (
                <div className="w-full h-1.5 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-500 transition-all duration-300"
                    style={{
                      width: `${Math.min((subscriptionStatus.usage.used / subscriptionStatus.usage.limit) * 100, 100)}%`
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
              <PlanCard
                plan="basic"
                subscriptionStatus={subscriptionStatus}
                isCreatingCheckout={isCreatingCheckout}
                onUpgradeClick={onUpgradeClick}
              />
              <PlanCard
                plan="plus"
                subscriptionStatus={subscriptionStatus}
                isCreatingCheckout={isCreatingCheckout}
                onUpgradeClick={onUpgradeClick}
              />
              <PlanCard
                plan="pro"
                subscriptionStatus={subscriptionStatus}
                isCreatingCheckout={isCreatingCheckout}
                onUpgradeClick={onUpgradeClick}
              />
            </div>
          </div>
        </div>
      ) : (
        <div className="text-sm text-gray-400">Loading subscription information...</div>
      )}
    </div>
  )
}
