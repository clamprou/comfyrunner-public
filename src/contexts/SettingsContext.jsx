/**
 * Settings Context
 * 
 * Manages application settings using React Context API.
 * Replaces the singleton settingsManager pattern.
 * 
 * Settings stored:
 * - comfyuiPath: Path to ComfyUI installation
 * - comfyuiValidation: Validation result for ComfyUI path
 * - comfyuiServer: ComfyUI server URL (default: http://localhost:8188)
 * - openaiApiKey: OpenAI API key (if needed)
 * - defaultWorkflow: Default workflow file
 * - aiWorkflowsOutputFolder: Output folder for AI workflows
 */

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { useLocalStorage } from '../hooks/index.js'
import { STORAGE_KEYS } from '../constants/storage.js'

// Default settings
const DEFAULT_SETTINGS = {
  comfyuiPath: null,
  comfyuiValidation: null,
  comfyuiServer: 'http://localhost:8188',
  openaiApiKey: null,
  defaultWorkflow: null,
  aiWorkflowsOutputFolder: null
}

// Create context
const SettingsContext = createContext(undefined)

/**
 * Settings Provider Component
 * 
 * Provides settings state and methods to child components.
 * Settings are persisted to localStorage automatically.
 */
export function SettingsProvider({ children }) {
  // Use localStorage hook to persist settings
  const [settings, setSettings] = useLocalStorage(STORAGE_KEYS.APP_SETTINGS, DEFAULT_SETTINGS)

  // Initialize settings from localStorage on mount
  useEffect(() => {
    // Settings are already loaded by useLocalStorage hook
    // This effect ensures we have valid defaults if localStorage is empty
    if (!settings || Object.keys(settings).length === 0) {
      setSettings(DEFAULT_SETTINGS)
    }
  }, []) // Only run on mount

  /**
   * Update a single setting
   * @param {string} key - Setting key
   * @param {any} value - Setting value
   */
  const setSetting = useCallback((key, value) => {
    setSettings(prev => ({
      ...prev,
      [key]: value
    }))
  }, [setSettings])

  /**
   * Set ComfyUI path and validation result
   * @param {string} path - ComfyUI installation path
   * @param {object|null} validationResult - Validation result object
   */
  const setComfyUIPath = useCallback((path, validationResult = null) => {
    setSettings(prev => ({
      ...prev,
      comfyuiPath: path,
      comfyuiValidation: validationResult
    }))
  }, [setSettings])

  /**
   * Set ComfyUI validation result only
   * @param {object|null} validationResult - Validation result object
   */
  const setComfyUIValidation = useCallback((validationResult) => {
    setSettings(prev => ({
      ...prev,
      comfyuiValidation: validationResult
    }))
  }, [setSettings])

  /**
   * Set AI workflows output folder
   * @param {string} path - Output folder path
   */
  const setAIWorkflowsOutputFolder = useCallback((path) => {
    setSettings(prev => ({
      ...prev,
      aiWorkflowsOutputFolder: path
    }))
  }, [setSettings])

  // Context value
  const value = {
    // State
    settings,
    
    // Methods
    setSetting,
    setComfyUIPath,
    setComfyUIValidation,
    setAIWorkflowsOutputFolder,
    
    // Convenience getters
    getComfyUIPath: () => settings.comfyuiPath,
    getAIWorkflowsOutputFolder: () => settings.aiWorkflowsOutputFolder,
    getSettings: () => ({ ...settings }) // Return a copy
  }

  return (
    <SettingsContext.Provider value={value}>
      {children}
    </SettingsContext.Provider>
  )
}

/**
 * Hook to access settings context
 * @returns {object} Settings context value
 * @throws {Error} If used outside SettingsProvider
 */
export function useSettings() {
  const context = useContext(SettingsContext)
  if (context === undefined) {
    throw new Error('useSettings must be used within a SettingsProvider')
  }
  return context
}
