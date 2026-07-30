// API Module - Backward compatibility re-export
// This file re-exports everything from the new modular structure
// Existing imports from '@/lib/api' will continue to work
// New code should import directly from '@/lib/api/auth', '@/lib/api/subscription', etc.

export * from './api/index'
