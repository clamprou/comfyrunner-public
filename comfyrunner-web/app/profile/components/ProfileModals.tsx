'use client'

import ConfirmationModal from '@/components/ConfirmationModal'
import SuccessModal from '@/components/SuccessModal'
import AccountDeletionModal from '@/components/profile/AccountDeletionModal'
import { SubscriptionStatus } from '@/lib/api'

interface ProfileModalsProps {
  // Upgrade confirmation modal
  showUpgradeConfirm: boolean
  pendingUpgradePlan: 'basic' | 'plus' | 'pro' | null
  subscriptionStatus: SubscriptionStatus | null
  onCloseUpgradeConfirm: () => void
  onConfirmUpgrade: () => void
  
  // Success modal
  showSuccessModal: boolean
  successMessage: string
  onCloseSuccessModal: () => void
  
  // Account deletion modal
  showDeletionModal: boolean
  isOAuthUser: boolean
  deletePassword: string
  deleteError: string | null
  isDeleting: boolean
  isReauthing: boolean
  showReauthConfirm: boolean
  showDeleteConfirm: boolean
  onCloseDeletionModal: () => void
  onPasswordChange: (password: string) => void
  onDeleteAccount: () => void
  setShowReauthConfirm: (show: boolean) => void
  setShowDeleteConfirm: (show: boolean) => void
  setDeletePassword: (password: string) => void
  setDeleteError: (error: string | null) => void
}

export default function ProfileModals({
  showUpgradeConfirm,
  pendingUpgradePlan,
  subscriptionStatus,
  onCloseUpgradeConfirm,
  onConfirmUpgrade,
  showSuccessModal,
  successMessage,
  onCloseSuccessModal,
  showDeletionModal,
  isOAuthUser,
  deletePassword,
  deleteError,
  isDeleting,
  isReauthing,
  showReauthConfirm,
  showDeleteConfirm,
  onCloseDeletionModal,
  onPasswordChange,
  onDeleteAccount,
  setShowReauthConfirm,
  setShowDeleteConfirm,
  setDeletePassword,
  setDeleteError,
}: ProfileModalsProps) {
  return (
    <>
      {/* Upgrade Confirmation Modal */}
      <ConfirmationModal
        isOpen={showUpgradeConfirm}
        onClose={onCloseUpgradeConfirm}
        onConfirm={() => onConfirmUpgrade()}
        title="Confirm Plan Change"
        message={
          pendingUpgradePlan
            ? (() => {
                const planOrder = { basic: 1, plus: 2, pro: 3 }
                const current = subscriptionStatus?.subscription_plan as keyof typeof planOrder
                const isUpgrade = !current || (planOrder[pendingUpgradePlan as keyof typeof planOrder] > (planOrder[current] ?? 0))
                if (!subscriptionStatus?.subscription_plan) return `Are you sure you want to upgrade to the ${pendingUpgradePlan.charAt(0).toUpperCase() + pendingUpgradePlan.slice(1)} plan? You will be redirected to complete payment.`
                if (isUpgrade) return `Are you sure you want to upgrade to the ${pendingUpgradePlan.charAt(0).toUpperCase() + pendingUpgradePlan.slice(1)} plan? The prorated amount will be charged to your payment method now; the upgrade completes only after payment succeeds.`
                return `Are you sure you want to change to the ${pendingUpgradePlan.charAt(0).toUpperCase() + pendingUpgradePlan.slice(1)} plan? Your billing will be prorated and you'll see a credit on your next invoice.`
              })()
            : 'Are you sure you want to proceed with this plan change?'
        }
        confirmText="Confirm"
        cancelText="Cancel"
        type="warning"
      />

      {/* Success Modal */}
      <SuccessModal
        isOpen={showSuccessModal}
        onClose={onCloseSuccessModal}
        title={
          successMessage.includes('upgraded') ? 'Subscription Upgraded' :
          successMessage.includes('changed') ? 'Subscription Changed' :
          'Success'
        }
        message={successMessage}
        buttonText="OK"
      />

      {/* Account Deletion Modal */}
      <AccountDeletionModal
        isOpen={showDeletionModal}
        isOAuthUser={isOAuthUser}
        deletePassword={deletePassword}
        deleteError={deleteError}
        isDeleting={isDeleting}
        isReauthing={isReauthing}
        onClose={onCloseDeletionModal}
        onPasswordChange={onPasswordChange}
        onDelete={onDeleteAccount}
      />
    </>
  )
}
