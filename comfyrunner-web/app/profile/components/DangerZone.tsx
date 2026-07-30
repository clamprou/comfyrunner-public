'use client'

interface DangerZoneProps {
  onDeleteClick: () => void
  isReauthing: boolean
}

export default function DangerZone({ onDeleteClick, isReauthing }: DangerZoneProps) {
  return (
    <div className="mt-8 bg-gray-900/30 border border-gray-800 rounded-2xl p-6">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-gray-300 mb-1">Danger Zone</h3>
        <p className="text-sm text-gray-500">
          Irreversible and destructive actions
        </p>
      </div>
      
      <div className="border-t border-gray-800 pt-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <h4 className="text-sm font-medium text-gray-300 mb-1">Delete Account</h4>
            <p className="text-xs text-gray-500 mb-2">
              This action is permanent and cannot be undone. All your data will be anonymized and your active subscriptions will be cancelled.
            </p>
          </div>
          <button
            onClick={onDeleteClick}
            disabled={isReauthing}
            className="flex-shrink-0 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-400 hover:text-gray-300 rounded-md transition-colors text-sm font-medium border border-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isReauthing ? 'Re-authenticating...' : 'Delete Account'}
          </button>
        </div>
      </div>
    </div>
  )
}
