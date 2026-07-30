'use client'

import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react'
import { getToken, removeToken, setToken as saveToken } from '@/lib/auth'
import { getUserInfo, getSubscriptionStatus, SubscriptionStatus } from '@/lib/api'

interface User {
  id: string
  email: string
  email_verified: boolean
}

interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  subscriptionStatus: SubscriptionStatus | null
  login: (token: string) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
  refreshSubscriptionStatus: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [subscriptionStatus, setSubscriptionStatus] = useState<SubscriptionStatus | null>(null)

  const refreshUser = useCallback(async () => {
    const token = getToken()
    if (!token) {
      setUser(null)
      setIsLoading(false)
      return
    }

    try {
      const userInfo = await getUserInfo()
      setUser(userInfo)
      setIsLoading(false)
    } catch (error) {
      // Token might be invalid, clear it
      console.error('Failed to refresh user:', error)
      removeToken()
      setUser(null)
      setIsLoading(false)
    }
  }, [])

  const refreshSubscriptionStatus = useCallback(async () => {
    const token = getToken()
    if (!token) {
      setSubscriptionStatus(null)
      return
    }

    try {
      const status = await getSubscriptionStatus()
      setSubscriptionStatus(status)
    } catch (error) {
      console.error('Failed to refresh subscription status:', error)
      setSubscriptionStatus(null)
    }
  }, [])

  const login = async (token: string) => {
    saveToken(token)
    await refreshUser()
    await refreshSubscriptionStatus()
  }

  const logout = () => {
    removeToken()
    setUser(null)
    setSubscriptionStatus(null)
  }

  useEffect(() => {
    refreshUser()
    refreshSubscriptionStatus()
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        subscriptionStatus,
        login,
        logout,
        refreshUser,
        refreshSubscriptionStatus,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
