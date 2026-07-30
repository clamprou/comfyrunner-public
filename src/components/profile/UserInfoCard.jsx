/**
 * UserInfoCard
 * 
 * Displays user account information, email, and action buttons.
 */

import React from 'react'
import { User, Mail, LogOut, ExternalLink } from 'lucide-react'

export default function UserInfoCard({ userInfo, webAppUrl, onLogout }) {
  if (!userInfo) return null

  const handleManageAccount = () => {
    if (window.electronAPI && window.electronAPI.openExternal) {
      window.electronAPI.openExternal(`${webAppUrl}/profile`)
    } else {
      window.open(`${webAppUrl}/profile`, '_blank')
    }
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
      <div className="flex items-center gap-4 mb-6">
        <div className="w-16 h-16 rounded-full bg-blue-600 flex items-center justify-center">
          <User className="h-8 w-8 text-white" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-gray-200">Account Information</h2>
          <p className="text-sm text-gray-400">Your account details</p>
        </div>
      </div>

      <div className="space-y-4">
        <div className="flex items-center gap-3 p-3 bg-gray-800 rounded-lg">
          <Mail className="h-5 w-5 text-gray-400 flex-shrink-0" />
          <div className="flex-1">
            <p className="text-xs text-gray-500 mb-1">Email</p>
            <p className="text-sm text-gray-200">{userInfo.email}</p>
          </div>
        </div>
      </div>

      {/* Manage Account on Web Button */}
      <div className="mt-4 pt-4 border-t border-gray-800">
        <button
          onClick={handleManageAccount}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-700 hover:bg-blue-600 text-gray-200 rounded-md transition-colors text-xs font-medium mb-3"
        >
          <ExternalLink className="h-3.5 w-3.5" />
          Manage Account on Web
        </button>
      </div>

      {/* Logout Button */}
      <div className="pt-4 border-t border-gray-800">
        <button
          onClick={onLogout}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-red-700 hover:bg-red-600 text-gray-200 rounded-md transition-colors text-xs font-medium"
        >
          <LogOut className="h-3.5 w-3.5" />
          Log Out
        </button>
      </div>
    </div>
  )
}
