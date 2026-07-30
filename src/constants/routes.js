// Route keys used for navigation
export const ROUTES = {
  // AI Workflows
  AI_COMPOSER: 'ai-composer',
  WORKFLOW_TYPE_SELECTION: 'workflow-type-selection',
  CREATE_WORKFLOW: 'create-workflow',
  
  // Manual Generation
  TEXT_TO_IMAGE: 'text-to-image',
  IMAGE_TO_VIDEO: 'image-to-video',
  TEXT_TO_VIDEO: 'text-to-video',
  
  // Settings & Profile
  SETTINGS: 'settings',
  PROFILE: 'profile',
}

// Sidebar menu item groups
export const ROUTE_GROUPS = {
  AI: 'ai',
  MANUAL: 'manual',
  SETTINGS: 'settings',
}

// Default route on app start
export const DEFAULT_ROUTE = ROUTES.AI_COMPOSER

// Route paths for React Router (hash routes: #/path)
export const ROUTE_PATHS = {
  [ROUTES.TEXT_TO_IMAGE]: '/text-to-image',
  [ROUTES.IMAGE_TO_VIDEO]: '/image-to-video',
  [ROUTES.TEXT_TO_VIDEO]: '/text-to-video',
  [ROUTES.AI_COMPOSER]: '/ai-composer',
  [ROUTES.WORKFLOW_TYPE_SELECTION]: '/workflow-type-selection',
  [ROUTES.CREATE_WORKFLOW]: '/create-workflow',
  [ROUTES.SETTINGS]: '/settings',
  [ROUTES.PROFILE]: '/profile',
}

export const PATH_OAUTH_CALLBACK = '/google-oauth-callback'
