import { defineStore } from 'pinia'
import axios from 'axios'
import { useAuthStore } from './auth'
import { API_ENDPOINTS } from '../config/api'

export const useChatStore = defineStore('chat', {
  state: () => ({
    // Current conversation
    currentConversation: null,
    messages: [],
    
    // All conversations
    conversations: [],
    
    // Loading states
    loading: false,
    sending: false,
    
    // Error handling
    error: null,
    
    // Pagination
    page: 1,
    hasMore: true
  }),

  getters: {
    /**
     * Get current conversation ID
     */
    currentConversationId: (state) => state.currentConversation?.id || null,
    
    /**
     * Check if conversation is active
     */
    hasActiveConversation: (state) => !!state.currentConversation,
    
    /**
     * Get message count
     */
    messageCount: (state) => state.messages.length,
    
    /**
     * Get conversation by ID
     */
    getConversationById: (state) => (id) => {
      return state.conversations.find(conv => conv.id === id)
    }
  },

  actions: {
    /**
     * Get authorization headers
     */
    getHeaders() {
      const authStore = useAuthStore()
      return {
        'Authorization': `Bearer ${authStore.token}`,
        'Content-Type': 'application/json'
      }
    },

    /**
     * Create new conversation
     */
    async createConversation(title = 'New Conversation', collectionName = null) {
      this.loading = true
      this.error = null
      
      try {
        const payload = { title }
        if (collectionName) {
          payload.collection_name = collectionName
        }
        
        const response = await axios.post(
          API_ENDPOINTS.chat.conversations,
          payload,
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          const conversation = response.data.data
          this.currentConversation = conversation
          this.messages = []
          
          // Add to conversations list
          this.conversations.unshift(conversation)
          
          return { success: true, data: conversation }
        }
        
        throw new Error('Failed to create conversation')
      } catch (error) {
        console.error('Create conversation error:', error)
        this.error = error.response?.data?.message || 'Failed to create conversation'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * List all conversations
     */
    async listConversations(options = {}) {
      const { 
        skip = 0, 
        limit = 20, 
        includeArchived = false 
      } = options
      
      this.loading = true
      this.error = null
      
      try {
        const response = await axios.get(
          API_ENDPOINTS.chat.conversations,
          {
            headers: this.getHeaders(),
            params: { skip, limit, include_archived: includeArchived }
          }
        )
        
        if (response.data.success) {
          this.conversations = response.data.data.conversations
          this.hasMore = response.data.data.conversations.length === limit
          
          return { success: true, data: response.data.data }
        }
        
        throw new Error('Failed to list conversations')
      } catch (error) {
        console.error('List conversations error:', error)
        this.error = error.response?.data?.message || 'Failed to list conversations'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * Get conversation details
     */
    async getConversation(conversationId) {
      this.loading = true
      this.error = null
      
      try {
        const response = await axios.get(
          API_ENDPOINTS.chat.conversation(conversationId),
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          this.currentConversation = response.data.data
          return { success: true, data: response.data.data }
        }
        
        throw new Error('Failed to get conversation')
      } catch (error) {
        console.error('Get conversation error:', error)
        this.error = error.response?.data?.message || 'Failed to get conversation'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * Get messages for conversation
     */
    async getMessages(conversationId) {
      this.loading = true
      this.error = null
      
      try {
        const response = await axios.get(
          API_ENDPOINTS.chat.messages(conversationId),
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          this.messages = response.data.data.messages
          return { success: true, data: response.data.data }
        }
        
        throw new Error('Failed to get messages')
      } catch (error) {
        console.error('Get messages error:', error)
        this.error = error.response?.data?.message || 'Failed to get messages'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * Send message in conversation
     */
    async sendMessage(conversationId, message) {
      this.sending = true
      this.error = null
      
      // Optimistically add user message
      const userMessage = {
        role: 'user',
        content: message,
        timestamp: new Date().toISOString()
      }
      this.messages.push(userMessage)
      
      try {
        console.log('Sending message to:', API_ENDPOINTS.chat.sendMessage(conversationId))
        console.log('Message:', message)
        
        const response = await axios.post(
          API_ENDPOINTS.chat.sendMessage(conversationId),
          { message },
          { 
            headers: this.getHeaders(),
            timeout: 120000 // 120 seconds (2 minutes) - increased for revision loops
          }
        )
        
        console.log('Response received:', response.data)
        
        if (response.data.success) {
          const result = response.data.data
          
          console.log('Result data:', result)
          
          // Validate answer exists
          if (!result.answer || result.answer.trim().length === 0) {
            throw new Error('Received empty answer from server')
          }
          
          // Clear any previous errors on success
          this.error = null
          
          // Add assistant message with enhanced accuracy data
          const assistantMessage = {
            role: 'assistant',
            content: result.answer,
            timestamp: new Date().toISOString(),
            sources: result.sources || [],
            accuracy_percentage: result.accuracy_percentage || 0,
            confidence_level: result.confidence_level || 'unknown',
            total_sources: result.total_sources || 0,
            metadata: {
              model: result.model,
              usage: result.usage,
              retrieval_metadata: result.retrieval_metadata,
              processing_time: result.processing_time,
              is_legal_document: result.is_legal_document
            }
          }
          this.messages.push(assistantMessage)
          
          // Update conversation in list
          const convIndex = this.conversations.findIndex(c => c.id === conversationId)
          if (convIndex !== -1) {
            this.conversations[convIndex].message_count += 2
            this.conversations[convIndex].updated_at = new Date().toISOString()
          }
          
          return { success: true, data: result }
        }
        
        throw new Error('Failed to send message')
      } catch (error) {
        console.error('Send message error:', error)
        console.error('Error response:', error.response?.data)
        console.error('Error status:', error.response?.status)
        
        // Handle specific error types
        let errorMessage = 'Failed to send message'
        
        if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
          errorMessage = 'Request timeout: The server is taking too long to respond. Please try again with a simpler question or check your connection.'
        } else if (error.response?.status === 503) {
          errorMessage = error.response?.data?.detail || 'Service temporarily unavailable. Please try again later.'
        } else if (error.response?.status === 500) {
          errorMessage = error.response?.data?.detail || error.response?.data?.message || 'Server error occurred. Please try again.'
        } else if (error.response?.data?.message) {
          errorMessage = error.response.data.message
        } else if (error.response?.data?.detail) {
          errorMessage = error.response.data.detail
        } else if (error.message) {
          errorMessage = error.message
        }
        
        this.error = errorMessage
        
        // Remove optimistic message on error
        this.messages.pop()
        
        return { success: false, error: errorMessage }
      } finally {
        this.sending = false
      }
    },

    /**
     * Quick ask without conversation (stateless)
     */
    async quickAsk(message, collectionName = null) {
      this.sending = true
      this.error = null
      
      try {
        const payload = { message }
        if (collectionName) {
          payload.collection_name = collectionName
        }
        
        const response = await axios.post(
          API_ENDPOINTS.chat.quickAsk,
          payload,
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          return { success: true, data: response.data.data }
        }
        
        throw new Error('Failed to get answer')
      } catch (error) {
        console.error('Quick ask error:', error)
        this.error = error.response?.data?.message || 'Failed to get answer'
        return { success: false, error: this.error }
      } finally {
        this.sending = false
      }
    },

    /**
     * Update conversation
     */
    async updateConversation(conversationId, updates) {
      this.loading = true
      this.error = null
      
      try {
        const response = await axios.patch(
          API_ENDPOINTS.chat.conversation(conversationId),
          updates,
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          // Update in list
          const convIndex = this.conversations.findIndex(c => c.id === conversationId)
          if (convIndex !== -1) {
            this.conversations[convIndex] = {
              ...this.conversations[convIndex],
              ...updates
            }
          }
          
          // Update current if it's active
          if (this.currentConversation?.id === conversationId) {
            this.currentConversation = {
              ...this.currentConversation,
              ...updates
            }
          }
          
          return { success: true, data: response.data.data }
        }
        
        throw new Error('Failed to update conversation')
      } catch (error) {
        console.error('Update conversation error:', error)
        this.error = error.response?.data?.message || 'Failed to update conversation'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * Delete conversation
     */
    async deleteConversation(conversationId) {
      this.loading = true
      this.error = null
      
      try {
        const response = await axios.delete(
          API_ENDPOINTS.chat.conversation(conversationId),
          { headers: this.getHeaders() }
        )
        
        if (response.data.success) {
          // Remove from list
          this.conversations = this.conversations.filter(c => c.id !== conversationId)
          
          // Clear current if deleted
          if (this.currentConversation?.id === conversationId) {
            this.currentConversation = null
            this.messages = []
          }
          
          return { success: true }
        }
        
        throw new Error('Failed to delete conversation')
      } catch (error) {
        console.error('Delete conversation error:', error)
        this.error = error.response?.data?.message || 'Failed to delete conversation'
        return { success: false, error: this.error }
      } finally {
        this.loading = false
      }
    },

    /**
     * Set active conversation
     */
    async setActiveConversation(conversationId) {
      // Get conversation details and messages
      await this.getConversation(conversationId)
      await this.getMessages(conversationId)
    },

    /**
     * Clear current conversation
     */
    clearCurrentConversation() {
      this.currentConversation = null
      this.messages = []
    },

    /**
     * Clear all state
     */
    clearAll() {
      this.currentConversation = null
      this.messages = []
      this.conversations = []
      this.error = null
      this.loading = false
      this.sending = false
    }
  }
})
