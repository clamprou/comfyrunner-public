import React from 'react'

// Plan hierarchy: trial < basic < plus < pro
const planOrder = { trial: 0, basic: 1, plus: 2, pro: 3 }

export const getPlanLevel = (plan: string | null): number => {
  if (!plan || plan === 'trial') return 0
  return planOrder[plan as keyof typeof planOrder] || 0
}

export const isPlanBigger = (plan1: string, plan2: string | null): boolean => {
  return getPlanLevel(plan1) > getPlanLevel(plan2)
}

export const getPlanIcon = (plan: string | null): React.ReactElement | null => {
  if (!plan || plan === 'trial') return null
  switch (plan) {
    case 'basic':
      return (
        <svg className="h-4 w-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
      )
    case 'plus':
      return (
        <svg className="h-4 w-4 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
        </svg>
      )
    case 'pro':
      return (
        <svg className="h-4 w-4 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
        </svg>
      )
    default:
      return null
  }
}

export const getPlanName = (plan: string | null): string => {
  if (!plan || plan === 'trial') return 'Free Trial'
  return plan.charAt(0).toUpperCase() + plan.slice(1)
}

export const getUsageText = (usage: { type: 'trial' | 'monthly'; used: number; limit: number } | undefined): string => {
  if (!usage) return 'N/A'
  if (usage.type === 'trial') {
    return `${usage.used}/${usage.limit} executions`
  } else if (usage.type === 'monthly') {
    return `${usage.used}/${usage.limit} executions`
  } else {
    return `${usage.used} executions`
  }
}
