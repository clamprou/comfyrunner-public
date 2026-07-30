import React, { useState } from 'react'
import { X, MessageCircle } from 'lucide-react'
import { useAuth } from '../../contexts/AuthContext.jsx'
import { submitFeedback } from '../../api/index.js'

export default function FeedbackModal({ isOpen, onClose }) {
  const { token, isAuthenticated } = useAuth()
  const [message, setMessage] = useState('')
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    const trimmed = message?.trim()
    if (!trimmed) {
      setError('Please enter a message.')
      return
    }
    if (!isAuthenticated && !email?.trim()) {
      setError('Please enter your email.')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      await submitFeedback({
        message: trimmed,
        email: isAuthenticated ? undefined : email.trim(),
        token: token || undefined,
      })
      setSuccess(true)
      setMessage('')
      setEmail('')
    } catch (err) {
      setError(err.message || 'Failed to submit feedback.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleClose = () => {
    if (!submitting) {
      setError(null)
      setSuccess(false)
      onClose()
    }
  }

  React.useEffect(() => {
    if (!isOpen) return
    const onKeyDown = (e) => {
      if (e.key === 'Escape') handleClose()
    }
    document.addEventListener('keydown', onKeyDown)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen])

  if (!isOpen) return null

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) handleClose()
  }

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
      onClick={handleBackdropClick}
    >
      <div className="bg-gray-900 border border-gray-700 rounded-xl shadow-2xl max-w-md w-full">
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <div className="flex items-center gap-2">
            <MessageCircle className="h-5 w-5 text-amber-400" />
            <h3 className="text-lg font-semibold text-gray-200">Send feedback</h3>
          </div>
          <button
            type="button"
            onClick={handleClose}
            disabled={submitting}
            className="p-1 text-gray-400 hover:text-gray-200 hover:bg-gray-800 rounded-lg transition-colors disabled:opacity-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          {success ? (
            <div className="space-y-4">
              <p className="text-green-400 text-sm">Thank you! Your feedback has been submitted.</p>
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-4 py-1.5 text-sm bg-amber-600 hover:bg-amber-700 text-white rounded-lg font-medium transition-colors"
                >
                  Close
                </button>
              </div>
            </div>
          ) : (
            <>
              {!isAuthenticated && (
                <div>
                  <label className="block text-xs font-medium text-gray-400 mb-1">Your email</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-amber-600 focus:border-transparent"
                  />
                </div>
              )}
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-1">Message</label>
                <textarea
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Tell us what you think..."
                  rows={4}
                  className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-gray-200 placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-amber-600 focus:border-transparent resize-y"
                />
              </div>
              {error && <p className="text-red-400 text-xs">{error}</p>}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={handleClose}
                  disabled={submitting}
                  className="px-3 py-1.5 text-sm text-gray-400 hover:text-gray-200 disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-1.5 text-sm bg-amber-600 hover:bg-amber-700 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg font-medium transition-colors"
                >
                  {submitting ? 'Sending...' : 'Send'}
                </button>
              </div>
            </>
          )}
        </form>
      </div>
    </div>
  )
}
