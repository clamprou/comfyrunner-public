/**
 * AdvancedSettings
 * 
 * Collapsible advanced settings panel for image generation parameters.
 */

import React from 'react'
import { Settings as SettingsIcon, ChevronDown, ChevronRight } from 'lucide-react'

export default function AdvancedSettings({
  showAdvanced,
  onToggle,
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
}) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between text-left hover:opacity-80 transition-opacity"
      >
        <div className="flex items-center gap-2 text-gray-200 font-medium">
          <SettingsIcon size={16} /> Advanced Settings
        </div>
        <div className="text-gray-400 hover:text-gray-200 transition-colors">
          {showAdvanced ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
        </div>
      </button>
      {showAdvanced && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-col">
            <label className="text-xs text-gray-400 mb-1">Negative Prompt</label>
            <textarea
              className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none resize-vertical min-h-[80px]"
              placeholder="Describe what you want to avoid..."
              value={negativePrompt}
              onChange={(e) => onNegativePromptChange(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="flex flex-col">
              <label className="text-xs text-gray-400 mb-1">Width</label>
              <input
                type="number"
                min={128}
                step={64}
                placeholder="e.g. 768"
                className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none"
                value={imageWidth}
                onChange={(e) => onImageWidthChange(e.target.value)}
              />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-400 mb-1">Height</label>
              <input
                type="number"
                min={128}
                step={64}
                placeholder="e.g. 768"
                className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none"
                value={imageHeight}
                onChange={(e) => onImageHeightChange(e.target.value)}
              />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-400 mb-1">Steps</label>
              <input
                type="number"
                min={1}
                max={200}
                placeholder="e.g. 25"
                className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none"
                value={numSteps}
                onChange={(e) => onNumStepsChange(e.target.value)}
              />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-400 mb-1">CFG Scale</label>
              <input
                type="number"
                step="0.5"
                min={1}
                max={20}
                placeholder="e.g. 7.5"
                className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none"
                value={cfgScale}
                onChange={(e) => onCfgScaleChange(e.target.value)}
              />
            </div>
            <div className="flex flex-col">
              <label className="text-xs text-gray-400 mb-1">Seed</label>
              <input
                type="number"
                placeholder="e.g. 1234567890"
                className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 p-2 focus:outline-none"
                value={seed}
                onChange={(e) => onSeedChange(e.target.value)}
              />
              <p className="text-xs text-gray-500 mt-1">Define the outcome of the generation</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
