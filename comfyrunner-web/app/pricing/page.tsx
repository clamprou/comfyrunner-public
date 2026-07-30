'use client'

import Link from 'next/link'
import { useAuth } from '@/contexts/AuthContext'
import PricingCard from '@/components/PricingCard'

export default function PricingPage() {
  const { isAuthenticated, subscriptionStatus } = useAuth()

  // Plan hierarchy: trial < basic < plus < pro
  const planOrder = { trial: 0, basic: 1, plus: 2, pro: 3 }
  
  const getPlanLevel = (plan: string | null) => {
    if (!plan || plan === 'trial') return 0
    return planOrder[plan as keyof typeof planOrder] || 0
  }
  
  const isPlanBigger = (plan1: string, plan2: string | null) => {
    return getPlanLevel(plan1) > getPlanLevel(plan2)
  }

  // Helper function to get button props for each plan
  const getPlanButtonProps = (planType: 'basic' | 'plus' | 'pro') => {
    if (!isAuthenticated) {
      return {
        ctaText: 'Get Started',
        ctaHref: '/signup',
        disabled: false,
        onClick: undefined,
        showCurrentBadge: false,
      }
    }

    const currentPlan = subscriptionStatus?.subscription_plan || 'trial'
    const isCurrentPlan = currentPlan === planType
    const isBigger = isPlanBigger(planType, currentPlan)
    const planNames = { basic: 'Basic', plus: 'Plus', pro: 'Pro' }

    if (isCurrentPlan) {
      return {
        ctaText: 'Current plan',
        ctaHref: undefined,
        disabled: true,
        onClick: undefined,
        showCurrentBadge: true,
      }
    } else if (isBigger) {
      return {
        ctaText: `Upgrade to ${planNames[planType]}`,
        ctaHref: '/profile',
        disabled: false,
        onClick: undefined,
        showCurrentBadge: false,
      }
    } else {
      return {
        ctaText: 'Current Plan Higher',
        ctaHref: undefined,
        disabled: true,
        onClick: undefined,
        showCurrentBadge: false,
      }
    }
  }

  const basicProps = getPlanButtonProps('basic')
  const plusProps = getPlanButtonProps('plus')
  const proProps = getPlanButtonProps('pro')

  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto text-center mb-16">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">
            Simple, Transparent Pricing
          </h1>
          <p className="text-xl text-gray-400">
            Choose the plan that works best for you. Start with 5 free workflow executions.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
          <PricingCard
            name="Basic"
            price="€5.99"
            description="Perfect for getting started with AI workflows"
            planType="basic"
            icon={
              <svg className="h-8 w-8 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            }
            features={[
              '500 workflow executions/month',
              'All AI features',
            ]}
            ctaText={basicProps.ctaText}
            ctaHref={basicProps.ctaHref}
            disabled={basicProps.disabled}
            onClick={basicProps.onClick}
            showCurrentBadge={basicProps.showCurrentBadge}
          />

          <PricingCard
            name="Plus"
            price="€14.99"
            description="For power users and small teams"
            planType="plus"
            highlighted={!plusProps.showCurrentBadge}
            icon={
              <svg className="h-8 w-8 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
              </svg>
            }
            features={[
              '2000 workflow executions/month',
              'All AI features',
              'More features coming soon',
            ]}
            ctaText={plusProps.ctaText}
            ctaHref={plusProps.ctaHref}
            disabled={plusProps.disabled}
            onClick={plusProps.onClick}
            showCurrentBadge={plusProps.showCurrentBadge}
          />

          <PricingCard
            name="Pro"
            price="€29.99"
            description="For professionals and large teams"
            planType="pro"
            icon={
              <svg className="h-8 w-8 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
              </svg>
            }
            features={[
              '5000 workflow executions/month',
              'All AI features',
              'Priority support',
              'More + extra features coming soon',
            ]}
            ctaText={proProps.ctaText}
            ctaHref={proProps.ctaHref}
            disabled={proProps.disabled}
            onClick={proProps.onClick}
            showCurrentBadge={proProps.showCurrentBadge}
          />
        </div>

        <div className="mt-16 text-center">
          <p className="text-gray-400 mb-4">
            Start with 5 free workflow executions. No credit card required for the free trial.
          </p>
          <p className="text-gray-300 mb-6">
            <Link href="/download" className="text-blue-400 hover:text-blue-300 font-medium underline">
              Download ComfyRunner
            </Link>{' '}
            to get started with your free trial.
          </p>
          <p className="text-sm text-gray-500">
            Need a custom plan? <a href="/contact" className="text-blue-400 hover:text-blue-300">Contact us</a>
          </p>
        </div>
      </div>
    </div>
  )
}
