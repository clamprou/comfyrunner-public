/**
 * LLM provider helpers for workflow execution limits.
 * Platform AI uses api-server credits; OpenAI/custom use the user's own endpoint.
 */

export const DEFAULT_LLM_PROVIDER = 'platform'
export const VALID_LLM_PROVIDERS = ['platform', 'openai', 'custom']

export function normalizeLlmProvider(provider) {
  const normalized = String(provider || DEFAULT_LLM_PROVIDER).toLowerCase().trim()
  return VALID_LLM_PROVIDERS.includes(normalized) ? normalized : DEFAULT_LLM_PROVIDER
}

export function isOwnLlmProvider(provider) {
  return provider === 'openai' || provider === 'custom'
}

export function usesPlatformLlm(provider) {
  return !isOwnLlmProvider(normalizeLlmProvider(provider))
}

export async function fetchLlmProvider(backendUrl) {
  try {
    const prefs = await fetch(`${backendUrl}/preferences`).then((r) => r.json())
    return normalizeLlmProvider(prefs.llmProvider)
  } catch {
    return DEFAULT_LLM_PROVIDER
  }
}
