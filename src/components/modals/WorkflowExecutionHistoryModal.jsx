import React, { useCallback, useEffect, useState } from 'react'
import { History, X, Loader2 } from 'lucide-react'

const DISPLAY_OPTIONS = [10, 20, 50]

function formatWhen(ts) {
  if (!ts) return '—'
  try {
    return new Date(ts).toLocaleString()
  } catch {
    return String(ts)
  }
}

function destinationLabel(outputDestination) {
  if (!outputDestination) return 'Unknown'
  if (outputDestination === 'youtube') return 'YouTube'
  if (outputDestination === 'local') return 'Saved locally'
  return outputDestination
}

function conceptLabel(workflowKind) {
  if (workflowKind === 'image_to_video') return 'Image prompt (concept)'
  if (workflowKind === 'text_to_image') return 'Workflow concept'
  return 'Workflow concept'
}

export default function WorkflowExecutionHistoryModal({
  isOpen,
  onClose,
  workflowId,
  workflowName,
  userId,
  backendUrl,
}) {
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [displayLimit, setDisplayLimit] = useState(50)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const loadHistory = useCallback(async () => {
    if (!userId || !workflowId || !backendUrl) return
    setLoading(true)
    setError('')
    setItems([])
    try {
      const params = new URLSearchParams({
        limit: String(displayLimit),
        offset: '0',
      })
      const res = await fetch(
        `${backendUrl}/workflows/${encodeURIComponent(workflowId)}/prompt-history?${params}`,
        { headers: { 'X-User-Id': userId } },
      )
      const data = await res.json().catch(() => ({}))
      if (!res.ok || !data.success) {
        setError(data.error || `Request failed (${res.status})`)
        return
      }
      setItems(data.history || [])
      setTotal(typeof data.total === 'number' ? data.total : (data.history || []).length)
    } catch (e) {
      setError(e?.message || 'Failed to load history')
    } finally {
      setLoading(false)
    }
  }, [userId, workflowId, backendUrl, displayLimit])

  useEffect(() => {
    if (isOpen) {
      loadHistory()
    }
  }, [isOpen, loadHistory])

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) onClose()
  }

  useEffect(() => {
    if (!isOpen) return
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
      onClick={handleBackdropClick}
    >
      <div className="bg-gray-900 border border-gray-700 rounded-xl shadow-2xl max-w-2xl w-full mx-4 max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between p-5 border-b border-gray-700 shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <div className="p-2 rounded-lg bg-blue-600/20 shrink-0">
              <History className="h-5 w-5 text-blue-400" />
            </div>
            <div className="min-w-0">
              <h3 className="text-lg font-semibold text-gray-200 truncate">Execution history</h3>
              {workflowName && (
                <p className="text-sm text-gray-400 truncate">{workflowName}</p>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 text-gray-400 hover:text-gray-200 hover:bg-gray-800 rounded-lg transition-colors shrink-0"
            aria-label="Close"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto flex-1 min-h-0">
          {loading && (
            <div className="flex items-center gap-2 text-gray-400 py-12 justify-center">
              <Loader2 className="h-6 w-6 animate-spin" />
              <span>Loading…</span>
            </div>
          )}

          {!loading && error && <p className="text-red-400 text-sm">{error}</p>}

          {!loading && !error && items.length === 0 && (
            <p className="text-gray-500 text-center py-12">No executions recorded yet.</p>
          )}

          {!loading && items.length > 0 && (
            <>
              <p className="text-xs text-gray-500 mb-4">
                Showing {items.length} of {total} stored run
                {total !== 1 ? 's' : ''}
              </p>
              <ul className="space-y-4">
                {items.map((entry, idx) => {
                  const prompts = Array.isArray(entry.prompts) ? entry.prompts : []
                  const kind = entry.workflow_kind
                  const dest = entry.output_destination
                  return (
                    <li
                      key={`${entry.timestamp}-${idx}`}
                      className="rounded-lg border border-gray-700/80 bg-gray-800/40 p-4"
                    >
                      <div className="flex flex-wrap items-center gap-2 mb-3">
                        <span className="text-sm font-medium text-gray-200">
                          {formatWhen(entry.timestamp)}
                        </span>
                        <span
                          className={`text-xs px-2 py-0.5 rounded-full font-medium border ${
                            dest === 'youtube'
                              ? 'bg-red-900/30 text-red-300 border-red-600/40'
                              : dest === 'local'
                                ? 'bg-emerald-900/30 text-emerald-300 border-emerald-600/40'
                                : 'bg-gray-700 text-gray-400 border-gray-600'
                          }`}
                        >
                          {destinationLabel(dest)}
                        </span>
                        {kind && (
                          <span className="text-xs px-2 py-0.5 rounded-full bg-gray-700 text-gray-300 border border-gray-600">
                            {kind === 'image_to_video'
                              ? 'Image → video'
                              : kind === 'text_to_image'
                                ? 'Text → image'
                                : 'Text → video'}
                          </span>
                        )}
                      </div>

                      {(entry.concept != null && entry.concept !== '') && (
                        <div className="mb-3">
                          <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-500 mb-1">
                            {conceptLabel(kind)}
                          </p>
                          <p className="text-sm text-gray-300 whitespace-pre-wrap break-words">
                            {entry.concept}
                          </p>
                        </div>
                      )}

                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-wide text-gray-500 mb-2">
                          AI-generated clip prompts
                        </p>
                        <ol className="list-decimal list-inside space-y-2 text-sm text-gray-300">
                          {prompts.map((p, i) => (
                            <li key={i} className="whitespace-pre-wrap break-words pl-1">
                              {p}
                            </li>
                          ))}
                        </ol>
                        {prompts.length === 0 && (
                          <p className="text-sm text-gray-500">No prompts stored for this run.</p>
                        )}
                      </div>
                    </li>
                  )
                })}
              </ul>
            </>
          )}
        </div>

        <div className="p-4 border-t border-gray-700 flex flex-wrap items-center justify-between gap-3 shrink-0">
          <div className="flex items-center gap-2">
            <label htmlFor="history-display-limit" className="text-sm text-gray-400 whitespace-nowrap">
              Display:
            </label>
            <select
              id="history-display-limit"
              value={displayLimit}
              onChange={(e) => setDisplayLimit(Number(e.target.value))}
              className="rounded-lg bg-gray-800 border border-gray-600 text-gray-100 text-sm px-2 py-1.5 focus:ring-2 focus:ring-blue-500 focus:border-transparent min-w-[5rem]"
            >
              {DISPLAY_OPTIONS.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm font-medium transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
