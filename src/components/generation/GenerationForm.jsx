/**
 * GenerationForm
 * 
 * Form component for text-to-image generation with prompt input and advanced settings.
 */

import React from 'react'
import { Loader2 } from 'lucide-react'
import AdvancedSettings from './AdvancedSettings.jsx'

export default function GenerationForm({
  prompt,
  onPromptChange,
  showAdvanced,
  onToggleAdvanced,
  negativePrompt,
  onNegativePromptChange,
  imageWidth,
  onImageWidthChange,
  imageHeight,
  onImageHeightChange,
  numSteps,
  onNumStepsChange,
  cfgScale,
  onCfgScaleChange,
  seed,
  onSeedChange,
  isGenerating,
  canGenerate,
  onGenerate,
}) {
  return (
    <div className="space-y-6">
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
        <label className="text-sm text-gray-300 mb-2">Prompt</label>
        <textarea
          className="w-full min-h-[200px] resize-vertical bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-3 focus:outline-none focus:ring-2 focus:ring-blue-600"
          placeholder="Describe the image you want to create…"
          value={prompt}
          onChange={(e) => onPromptChange(e.target.value)}
        />
      </div>

      <AdvancedSettings
        showAdvanced={showAdvanced}
        onToggle={onToggleAdvanced}
        negativePrompt={negativePrompt}
        onNegativePromptChange={onNegativePromptChange}
        imageWidth={imageWidth}
        onImageWidthChange={onImageWidthChange}
        imageHeight={imageHeight}
        onImageHeightChange={onImageHeightChange}
        numSteps={numSteps}
        onNumStepsChange={onNumStepsChange}
        cfgScale={cfgScale}
        onCfgScaleChange={onCfgScaleChange}
        seed={seed}
        onSeedChange={onSeedChange}
      />

      <div className="flex items-center gap-3">
        <button
          onClick={onGenerate}
          disabled={!canGenerate || isGenerating}
          className={[
            'px-4 py-2 rounded-lg font-medium transition-colors',
            isGenerating || !canGenerate
              ? 'bg-gray-700 text-gray-300 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-500 text-white',
          ].join(' ')}
        >
          {isGenerating ? (
            <span className="inline-flex items-center gap-2">
              <Loader2 className="animate-spin" size={16} /> Generating...
            </span>
          ) : (
            'Generate Image'
          )}
        </button>
      </div>
    </div>
  )
}
