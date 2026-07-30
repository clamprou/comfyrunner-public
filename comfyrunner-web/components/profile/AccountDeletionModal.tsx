interface AccountDeletionModalProps {
  isOpen: boolean
  isOAuthUser: boolean
  deletePassword: string
  deleteError: string | null
  isDeleting: boolean
  isReauthing: boolean
  onClose: () => void
  onPasswordChange: (password: string) => void
  onDelete: () => void
}

export default function AccountDeletionModal({
  isOpen,
  isOAuthUser,
  deletePassword,
  deleteError,
  isDeleting,
  isReauthing,
  onClose,
  onPasswordChange,
  onDelete,
}: AccountDeletionModalProps) {
  if (!isOpen) return null

  if (isOAuthUser) {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 w-full max-w-md mx-4">
          <h3 className="text-lg font-semibold text-gray-200 mb-2">Confirm Account Deletion</h3>
          <div className="space-y-4">
            <div className="bg-red-900/20 border border-red-600/30 rounded-lg p-4">
              <p className="text-sm text-red-300 font-medium mb-2">⚠️ Warning: This action cannot be undone</p>
              <ul className="text-xs text-red-200 space-y-1 list-disc list-inside">
                <li>All your personal data will be anonymized</li>
                <li>Your active subscriptions will be cancelled</li>
                <li>All your workflows will be deactivated</li>
                <li>You will lose access to all your account features</li>
              </ul>
            </div>
            <p className="text-sm text-gray-400">
              You have been re-authenticated. Are you sure you want to proceed with account deletion?
            </p>
            {deleteError && (
              <p className="text-sm text-red-400">{deleteError}</p>
            )}
          </div>
          <div className="flex items-center gap-3 mt-6">
            <button
              onClick={onClose}
              disabled={isDeleting}
              className="flex-1 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded-md transition-colors text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
            <button
              onClick={onDelete}
              disabled={isDeleting}
              className="flex-1 px-4 py-2 bg-red-700 hover:bg-red-600 text-gray-200 rounded-md transition-colors text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isDeleting ? 'Deleting...' : 'Yes, Delete My Account'}
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 w-full max-w-md mx-4">
        <h3 className="text-lg font-semibold text-gray-200 mb-2">Delete Account</h3>
        <p className="text-sm text-gray-400 mb-4">
          Are you sure you want to delete your account? This action cannot be undone. All your data will be anonymized and your active subscriptions will be cancelled.
        </p>
        <div className="space-y-3">
          <p className="text-sm text-gray-400">
            To confirm account deletion, please enter your password:
          </p>
          <input
            type="password"
            value={deletePassword}
            onChange={(e) => {
              onPasswordChange(e.target.value)
            }}
            placeholder="Enter your password"
            className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-md text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-red-600 focus:border-transparent"
            disabled={isDeleting}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && deletePassword && !isDeleting) {
                onDelete()
              }
            }}
          />
          {deleteError && (
            <p className="text-sm text-red-400">{deleteError}</p>
          )}
        </div>
        <div className="flex items-center gap-3 mt-6">
          <button
            onClick={onClose}
            disabled={isDeleting}
            className="flex-1 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded-md transition-colors text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Cancel
          </button>
          <button
            onClick={onDelete}
            disabled={isDeleting || !deletePassword}
            className="flex-1 px-4 py-2 bg-red-700 hover:bg-red-600 text-gray-200 rounded-md transition-colors text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isDeleting ? 'Deleting...' : 'Delete Account'}
          </button>
        </div>
      </div>
    </div>
  )
}
