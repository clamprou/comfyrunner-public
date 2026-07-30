// Custom event names used throughout the app
export const EVENTS = {
  // Navigation
  NAVIGATE: 'navigate',
  
  // Settings
  SETTINGS_UPDATED: 'settingsUpdated',
  
  // Workflows
  WORKFLOWS_UPDATED: 'workflowsUpdated',
  
  // OAuth
  GOOGLE_OAUTH_CALLBACK: 'google-oauth-callback',
}

// Event detail types for OAuth callback
export const OAUTH_EVENT_TYPES = {
  SUCCESS: 'google-oauth-success',
  ERROR: 'google-oauth-error',
}
