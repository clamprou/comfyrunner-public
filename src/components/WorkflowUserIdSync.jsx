/**
 * WorkflowUserIdSync Component
 * 
 * Syncs userId from AuthContext to WorkflowContext.
 * This component must be rendered inside both AuthProvider and WorkflowProvider.
 */
import { useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext.jsx'
import { useWorkflows } from '../hooks/useWorkflows.js'

export function WorkflowUserIdSync() {
  const { userId } = useAuth()
  const { setUserId, clearWorkflows } = useWorkflows()

  useEffect(() => {
    if (userId) {
      setUserId(userId)
    } else {
      // Clear workflows from memory when user logs out (but keep in localStorage)
      clearWorkflows()
      setUserId(null)
    }
  }, [userId, setUserId, clearWorkflows])

  return null // This component doesn't render anything
}
