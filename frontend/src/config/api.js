/**
 * API Configuration
 * Centralized configuration for API endpoints
 */

// Backend URL - Change this if backend is running on different port
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

// API version
export const API_VERSION = 'v1'

// Full API URL with version
export const API_URL = `${API_BASE_URL}/api/${API_VERSION}`

// Endpoints
export const API_ENDPOINTS = {
  // Auth
  auth: {
    login: `${API_URL}/auth/login`,
    register: `${API_URL}/auth/register`,
    logout: `${API_URL}/auth/logout`,
    refresh: `${API_URL}/auth/refresh`,
    me: `${API_URL}/auth/me`,
    changePassword: `${API_URL}/auth/change-password`,
    profile: `${API_URL}/auth/profile`
  },
  
  // Documents
  documents: {
    list: `${API_URL}/documents`,
    upload: `${API_URL}/documents/upload`,
    search: `${API_URL}/documents/search`,
    get: (id) => `${API_URL}/documents/${id}`,
    delete: (id) => `${API_URL}/documents/${id}`,
    collections: `${API_URL}/documents/collections`
  },
  
  // Chat
  chat: {
    conversations: `${API_URL}/chat/conversations`,
    conversation: (id) => `${API_URL}/chat/conversations/${id}`,
    messages: (id) => `${API_URL}/chat/conversations/${id}/messages`,
    sendMessage: (id) => `${API_URL}/chat/conversations/${id}/messages`,
    quickAsk: `${API_URL}/chat/ask`
  },
  
  // Users
  users: {
    stats: `${API_URL}/users/stats`,
    activity: `${API_URL}/users/activity`
  },
  
  // System
  system: {
    health: `${API_BASE_URL}/api/health`,
    metrics: `${API_BASE_URL}/api/metrics`,
    agenticStatus: `${API_BASE_URL}/api/agentic/status`
  }
}

export default {
  API_BASE_URL,
  API_VERSION,
  API_URL,
  API_ENDPOINTS
}

