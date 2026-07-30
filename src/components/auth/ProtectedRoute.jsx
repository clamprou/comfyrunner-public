import React from 'react'
import { useAuth } from '../../contexts/AuthContext.jsx'
import LoginForm from './LoginForm.jsx'
import { TopBar } from '../layout/index.js'

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="flex flex-col h-screen w-screen bg-gray-950">
        <TopBar />
        <div className="flex items-center justify-center flex-1">
          <div className="text-gray-400">Loading...</div>
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div className="flex flex-col h-screen w-screen bg-gray-950">
        <TopBar />
        <div className="flex items-center justify-center flex-1 p-4">
          <LoginForm />
        </div>
      </div>
    )
  }

  return <>{children}</>
}
