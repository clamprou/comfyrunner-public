/**
 * useUserProfile
 * 
 * Custom hook for fetching and managing user profile data.
 */

import { useState, useEffect, useRef } from 'react'
import { BASE_API_URL } from '../config/api.js'

export function useUserProfile(token, logout) {
  const [userInfo, setUserInfo] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const fetchingRef = useRef(false)

  useEffect(() => {
    if (!token) {
      setIsLoading(false)
      return
    }

    // Prevent multiple simultaneous fetches
    if (fetchingRef.current) {
      return
    }

    fetchingRef.current = true
    let isMounted = true

    const fetchUserInfo = async () => {
      try {
        const response = await fetch(`${BASE_API_URL}/auth/me`, {
          method: 'GET',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
        })

        if (!isMounted) {
          fetchingRef.current = false
          return
        }

        if (response.ok) {
          const data = await response.json()
          setUserInfo(data)
        } else {
          const errorText = await response.text()
          let errorData = null
          try {
            errorData = JSON.parse(errorText)
          } catch (e) {
            errorData = { detail: errorText }
          }

          if (response.status === 401) {
            setError('Authentication failed. Please log in again.')
            if (logout) {
              logout()
            }
          } else {
            setError(errorData.detail || 'Failed to load user information')
          }
        }
      } catch (err) {
        if (!isMounted) {
          fetchingRef.current = false
          return
        }
        console.error('Error fetching user info:', err)
        setError('Error loading user information: ' + err.message)
      } finally {
        if (isMounted) {
          setIsLoading(false)
          fetchingRef.current = false
        }
      }
    }

    fetchUserInfo()

    return () => {
      isMounted = false
      fetchingRef.current = false
    }
    // Only run when token changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  return { userInfo, isLoading, error }
}
