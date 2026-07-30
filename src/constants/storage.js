// localStorage key names
export const STORAGE_KEYS = {
  // Authentication
  AUTH_TOKEN: 'authToken',
  
  // Settings
  APP_SETTINGS: 'appSettings',
  USER_PREFERENCES: 'userPreferences',
  
  // Workflows (user-specific, template: `userWorkflows_${userId}`)
  USER_WORKFLOWS_PREFIX: 'userWorkflows_',
}

// Helper function to get user-specific workflow storage key
export const getUserWorkflowsKey = (userId) => {
  return `${STORAGE_KEYS.USER_WORKFLOWS_PREFIX}${userId}`
}
