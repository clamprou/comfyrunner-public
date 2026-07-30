/**
 * Workflow Context
 * 
 * Manages user workflows using React Context API.
 * Replaces the singleton workflowManager pattern.
 * 
 * Features:
 * - User-specific workflow storage (per userId)
 * - Automatic localStorage persistence
 * - Workflow CRUD operations
 * - User ID management
 */

import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react'
import { getUserWorkflowsKey } from '../constants/storage.js'

// Create context
const WorkflowContext = createContext(undefined)

/**
 * Workflow Provider Component
 *
 * Provides workflow state and methods to child components.
 * Workflows are persisted to localStorage per user.
 * Load only when userId/storageKey changes; save when workflows change.
 * No save/load loop: we never "load" as a reaction to "save".
 */
export function WorkflowProvider({ children }) {
  const [userId, setUserIdState] = useState(null)
  const [workflows, setWorkflows] = useState([])
  const storageKeyRef = useRef(null)

  const getStorageKey = useCallback(() => {
    if (!userId) return null
    return getUserWorkflowsKey(userId)
  }, [userId])

  const storageKey = getStorageKey()

  // Load from localStorage only when storageKey (userId) changes. Do NOT depend on stored value.
  useEffect(() => {
    if (!storageKey) {
      setWorkflows([])
      storageKeyRef.current = null
      return
    }
    storageKeyRef.current = storageKey
    try {
      const raw = window.localStorage.getItem(storageKey)
      const stored = raw ? JSON.parse(raw) : []
      const withUserId = Array.isArray(stored)
        ? stored.map((w) => ({ ...w, userId: w.userId || userId }))
        : []
      setWorkflows(withUserId)
    } catch (e) {
      console.error('WorkflowContext: load from localStorage failed', e)
      setWorkflows([])
    }
  }, [storageKey, userId])

  // Save to localStorage when workflows change. Never triggers a load.
  useEffect(() => {
    if (!storageKey || storageKeyRef.current !== storageKey) return
    try {
      const toSave = workflows.map((w) => ({ ...w, userId: w.userId || userId }))
      window.localStorage.setItem(storageKey, JSON.stringify(toSave))
    } catch (e) {
      console.error('WorkflowContext: save to localStorage failed', e)
    }
  }, [workflows, userId, storageKey])

  /**
   * Set the current user ID
   * This will load workflows for that user from localStorage
   * @param {string|null} newUserId - User ID or null to clear
   */
  const setUserId = useCallback((newUserId) => {
    setUserIdState(newUserId)
    // Workflows will be loaded automatically via useEffect when storageKey changes
  }, [])

  /**
   * Clear workflows from memory (but keep in localStorage)
   * Useful when logging out but wanting to preserve workflows
   */
  const clearWorkflows = useCallback(() => {
    setWorkflows([])
  }, [])

  /**
   * Clear workflows from both memory and localStorage
   * Use this only if you want to permanently delete workflows
   */
  const clearWorkflowsFromStorage = useCallback(() => {
    if (storageKey) {
      try {
        window.localStorage.removeItem(storageKey)
      } catch (e) {
        console.error('WorkflowContext: clear storage failed', e)
      }
      setWorkflows([])
    }
  }, [storageKey])

  /**
   * Generate a workflow name from a concept
   * @param {string} concept - The workflow concept
   * @returns {string} Generated name
   */
  const generateWorkflowName = useCallback((concept) => {
    const words = concept.split(' ').slice(0, 4)
    return words.join(' ') + (words.length < 4 ? ' Workflow' : '')
  }, [])

  /**
   * Add a new workflow
   * @param {object} workflowData - Workflow data
   * @returns {object} The created workflow
   */
  const addWorkflow = useCallback((workflowData) => {
    const newWorkflow = {
      id: Date.now().toString(),
      name: workflowData.name || generateWorkflowName(workflowData.concept),
      description: workflowData.description || workflowData.concept,
      concept: workflowData.concept,
      numberOfClips: workflowData.numberOfClips,
      videoWorkflowFile: workflowData.videoWorkflowFile,
      imageWorkflowFile: workflowData.imageWorkflowFile,
      schedule: workflowData.schedule || 1,
      negativePrompt: workflowData.negativePrompt || '',
      width: workflowData.width || '',
      height: workflowData.height || '',
      fps: workflowData.fps || '',
      steps: workflowData.steps || '',
      length: workflowData.length || '',
      seed: workflowData.seed || '',
      autoUploadToYouTube: Boolean(workflowData.autoUploadToYouTube),
      status: 'draft',
      lastRun: null,
      userId: userId,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString()
    }

    setWorkflows(prev => [newWorkflow, ...prev])
    return newWorkflow
  }, [userId, generateWorkflowName])

  /**
   * Update an existing workflow
   * @param {string} id - Workflow ID
   * @param {object} workflowData - Updated workflow data
   * @returns {object|null} The updated workflow or null if not found
   */
  const updateWorkflow = useCallback((id, workflowData) => {
    setWorkflows(prev => {
      const workflowIndex = prev.findIndex(w => w.id === id)
      if (workflowIndex === -1) return prev

      const existingWorkflow = prev[workflowIndex]
      const updatedWorkflow = {
        ...existingWorkflow,
        name: workflowData.name || existingWorkflow.name,
        description: workflowData.description || workflowData.concept || existingWorkflow.description,
        concept: workflowData.concept || existingWorkflow.concept,
        numberOfClips: workflowData.numberOfClips !== undefined ? workflowData.numberOfClips : existingWorkflow.numberOfClips,
        videoWorkflowFile: workflowData.videoWorkflowFile !== undefined
          ? workflowData.videoWorkflowFile
          : existingWorkflow.videoWorkflowFile,
        imageWorkflowFile: workflowData.imageWorkflowFile !== undefined
          ? workflowData.imageWorkflowFile
          : existingWorkflow.imageWorkflowFile,
        schedule: workflowData.schedule !== undefined ? workflowData.schedule : (existingWorkflow.schedule || 1),
        negativePrompt: workflowData.negativePrompt !== undefined ? workflowData.negativePrompt : (existingWorkflow.negativePrompt || ''),
        width: workflowData.width !== undefined ? workflowData.width : (existingWorkflow.width || ''),
        height: workflowData.height !== undefined ? workflowData.height : (existingWorkflow.height || ''),
        fps: workflowData.fps !== undefined ? workflowData.fps : (existingWorkflow.fps || ''),
        steps: workflowData.steps !== undefined ? workflowData.steps : (existingWorkflow.steps || ''),
        length: workflowData.length !== undefined ? workflowData.length : (existingWorkflow.length || ''),
        seed: workflowData.seed !== undefined ? workflowData.seed : (existingWorkflow.seed || ''),
        autoUploadToYouTube: workflowData.autoUploadToYouTube !== undefined
          ? Boolean(workflowData.autoUploadToYouTube)
          : Boolean(existingWorkflow.autoUploadToYouTube),
        updatedAt: new Date().toISOString()
      }

      const newWorkflows = [...prev]
      newWorkflows[workflowIndex] = updatedWorkflow
      return newWorkflows
    })

    // Return the updated workflow
    const updated = workflows.find(w => w.id === id)
    return updated ? { ...updated, ...workflowData, updatedAt: new Date().toISOString() } : null
  }, [workflows])

  /**
   * Delete a workflow
   * @param {string} id - Workflow ID
   */
  const deleteWorkflow = useCallback((id) => {
    setWorkflows(prev => prev.filter(w => w.id !== id))
  }, [])

  /**
   * Get all workflows for the current user
   * @returns {array} Array of workflows
   */
  const getWorkflows = useCallback(() => {
    if (!userId) return []
    return workflows.filter(w => w.userId === userId)
  }, [userId, workflows])

  /**
   * Get a workflow by ID
   * @param {string} id - Workflow ID
   * @returns {object|null} The workflow or null if not found
   */
  const getWorkflowById = useCallback((id) => {
    const workflow = workflows.find(w => w.id === id)
    if (workflow && workflow.userId === userId) {
      return workflow
    }
    return null
  }, [userId, workflows])

  // Context value
  const value = {
    // State
    workflows: getWorkflows(),
    userId,

    // Methods
    setUserId,
    clearWorkflows,
    clearWorkflowsFromStorage,
    addWorkflow,
    updateWorkflow,
    deleteWorkflow,
    getWorkflows,
    getWorkflowById,
  }

  return (
    <WorkflowContext.Provider value={value}>
      {children}
    </WorkflowContext.Provider>
  )
}

/**
 * Hook to access workflow context
 * @returns {object} Workflow context value
 * @throws {Error} If used outside WorkflowProvider
 */
export function useWorkflows() {
  const context = useContext(WorkflowContext)
  if (context === undefined) {
    throw new Error('useWorkflows must be used within a WorkflowProvider')
  }
  return context
}
