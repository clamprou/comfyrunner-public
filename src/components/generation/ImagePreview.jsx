/**
 * ImagePreview
 * 
 * Displays the generated image with loading state and download button.
 */

import React from 'react'
import { Download, Loader2 } from 'lucide-react'

export default function ImagePreview({
  isGenerating,
  imageUrl,
  statusMessage,
  promptId,
  onDownload,
}) {
  return (
    <div className="flex flex-col bg-gray-900 border border-gray-800 rounded-xl p-4">
      <div className="flex-1 rounded-lg bg-gray-950 border border-gray-800 min-h-[240px] md:min-h-[300px] flex items-center justify-center overflow-hidden">
        {isGenerating && (
          <div className="flex flex-col items-center gap-3 text-gray-300">
            <span className="h-10 w-10 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            <div className="text-sm">{statusMessage}</div>
            {promptId && <div className="text-xs text-gray-400">Prompt ID: {promptId}</div>}
          </div>
        )}
        {!isGenerating && imageUrl && (
          <img src={imageUrl} alt="Generated" className="object-contain max-h-full" />
        )}
        {!isGenerating && !imageUrl && (
          <div className="text-sm text-gray-400">No image yet. Enter a prompt and generate.</div>
        )}
      </div>

      <div className="mt-4">
        <button
          onClick={onDownload}
          disabled={!imageUrl}
          className={[
            'inline-flex items-center gap-2 px-3 py-2 rounded-md transition-colors',
            imageUrl
              ? 'bg-gray-800 hover:bg-gray-700 text-gray-100'
              : 'bg-gray-800/60 text-gray-500 cursor-not-allowed',
          ].join(' ')}
        >
          <Download size={16} /> Download Image
        </button>
      </div>
    </div>
  )
}
