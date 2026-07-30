import React, { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { WorkflowFileUpload } from '../components/workflow/index.js'
import { ComfyUIErrorModal } from '../components/modals/index.js'
import { GenerationForm, ImagePreview } from '../components/generation/index.js'
import { useSettings } from '../hooks/useSettings.js'
import { useImageGeneration } from '../hooks/index.js'
import { ROUTES, ROUTE_PATHS } from '../constants/routes.js'

export default function TextToImage() {
  const navigate = useNavigate()
  const { getSettings } = useSettings()
  const [prompt, setPrompt] = useState('')
  const [negativePrompt, setNegativePrompt] = useState('')
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [workflowFile, setWorkflowFile] = useState(null)
  const [imageWidth, setImageWidth] = useState('')
  const [imageHeight, setImageHeight] = useState('')
  const [numSteps, setNumSteps] = useState('')
  const [cfgScale, setCfgScale] = useState('')
  const [seed, setSeed] = useState('')

  const {
    isGenerating,
    imageUrl,
    promptId,
    statusMessage,
    showComfyUIError,
    setShowComfyUIError,
    startGeneration,
    handleDownload,
  } = useImageGeneration(getSettings)

  const handleGenerate = useCallback(() => {
    startGeneration(
      prompt,
      negativePrompt,
      workflowFile,
      imageWidth,
      imageHeight,
      numSteps,
      cfgScale,
      seed
    )
  }, [
    prompt,
    negativePrompt,
    workflowFile,
    imageWidth,
    imageHeight,
    numSteps,
    cfgScale,
    seed,
    startGeneration,
  ])

  const canGenerate = prompt.trim() && workflowFile

  return (
    <div className="p-6 h-full">
      <div className="mb-4">
        <h2 className="text-gray-200 text-base font-semibold">Text to Image</h2>
        <div className="mt-2">
          <WorkflowFileUpload value={workflowFile} onChange={setWorkflowFile} />
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left section */}
        <GenerationForm
          prompt={prompt}
          onPromptChange={setPrompt}
          showAdvanced={showAdvanced}
          onToggleAdvanced={() => setShowAdvanced((v) => !v)}
          negativePrompt={negativePrompt}
          onNegativePromptChange={setNegativePrompt}
          imageWidth={imageWidth}
          onImageWidthChange={setImageWidth}
          imageHeight={imageHeight}
          onImageHeightChange={setImageHeight}
          numSteps={numSteps}
          onNumStepsChange={setNumSteps}
          cfgScale={cfgScale}
          onCfgScaleChange={setCfgScale}
          seed={seed}
          onSeedChange={setSeed}
          isGenerating={isGenerating}
          canGenerate={canGenerate}
          onGenerate={handleGenerate}
        />

        {/* Right panel */}
        <ImagePreview
          isGenerating={isGenerating}
          imageUrl={imageUrl}
          statusMessage={statusMessage}
          promptId={promptId}
          onDownload={handleDownload}
        />
      </div>
      <ComfyUIErrorModal isOpen={showComfyUIError} onClose={() => setShowComfyUIError(false)} />
    </div>
  )
}
