/**
 * Detect AI Workflow type from stored workflow fields.
 * Types are inferred from which ComfyUI workflow files are present.
 */
export function getWorkflowType(workflow) {
  const hasImage = Boolean(workflow?.imageWorkflowFile)
  const hasVideo = Boolean(workflow?.videoWorkflowFile)

  if (hasImage && hasVideo) return 'image-to-video'
  if (hasImage) return 'text-to-image'
  return 'text-to-video'
}

export function isTextToImageWorkflow(workflow) {
  return getWorkflowType(workflow) === 'text-to-image'
}

export function isVideoWorkflow(workflow) {
  return getWorkflowType(workflow) !== 'text-to-image'
}
