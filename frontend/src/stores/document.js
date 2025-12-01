import { defineStore } from 'pinia'
import axios from 'axios'
import { API_ENDPOINTS } from '../config/api'

export const useDocumentStore = defineStore('document', {
  state: () => ({
    documents: [],
    searchResults: [],
    currentDocument: null,
    collections: [],
    loading: false,
    error: null,
    
    // Pagination
    currentPage: 1,
    pageSize: 10,
    totalDocuments: 0,
    
    // Upload state
    uploadProgress: 0,
    uploading: false,
    
    // Search state
    searching: false,
    lastQuery: '',
    searchTime: 0
  }),

  getters: {
    totalPages: (state) => Math.ceil(state.totalDocuments / state.pageSize),
    
    hasDocuments: (state) => state.documents.length > 0,
    
    hasSearchResults: (state) => state.searchResults.length > 0
  },

  actions: {
    // Get auth token from localStorage
    getAuthHeader() {
      const token = localStorage.getItem('access_token')
      return token ? { Authorization: `Bearer ${token}` } : {}
    },

    // Upload document
    async uploadDocument(file) {
      this.uploading = true
      this.uploadProgress = 0
      this.error = null

      try {
        const formData = new FormData()
        formData.append('file', file)

        const response = await axios.post(
          API_ENDPOINTS.documents.upload,
          formData,
          {
            headers: {
              ...this.getAuthHeader(),
              'Content-Type': 'multipart/form-data'
            },
            onUploadProgress: (progressEvent) => {
              this.uploadProgress = Math.round(
                (progressEvent.loaded * 100) / progressEvent.total
              )
            }
          }
        )

        // Refresh document list after upload
        await this.fetchDocuments()
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Upload failed'
        throw error
      } finally {
        this.uploading = false
        this.uploadProgress = 0
      }
    },

    // Search documents
    async searchDocuments(query, options = {}) {
      this.searching = true
      this.error = null
      this.lastQuery = query
      
      const startTime = Date.now()

      try {
        const response = await axios.post(
          API_ENDPOINTS.documents.search,
          {
            query,
            top_k: options.topK || 10,
            similarity_threshold: options.threshold || 0.2,
            filters: options.filters || null
          },
          {
            headers: this.getAuthHeader()
          }
        )

        this.searchResults = response.data.results || []
        this.searchTime = (Date.now() - startTime) / 1000
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Search failed'
        throw error
      } finally {
        this.searching = false
      }
    },

    // Fetch documents list
    async fetchDocuments(page = 1, pageSize = 10) {
      this.loading = true
      this.error = null
      this.currentPage = page
      this.pageSize = pageSize

      try {
        const response = await axios.get(
          API_ENDPOINTS.documents.list,
          {
            params: { page, page_size: pageSize },
            headers: this.getAuthHeader()
          }
        )

        this.documents = response.data.documents || []
        this.totalDocuments = response.data.total || 0
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Failed to fetch documents'
        throw error
      } finally {
        this.loading = false
      }
    },

    // Get document details
    async fetchDocumentDetails(documentId) {
      this.loading = true
      this.error = null

      try {
        const response = await axios.get(
          API_ENDPOINTS.documents.get(documentId),
          {
            headers: this.getAuthHeader()
          }
        )

        this.currentDocument = response.data
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Failed to fetch document details'
        throw error
      } finally {
        this.loading = false
      }
    },

    // Delete document
    async deleteDocument(documentId) {
      this.loading = true
      this.error = null

      try {
        const response = await axios.delete(
          API_ENDPOINTS.documents.delete(documentId),
          {
            headers: this.getAuthHeader()
          }
        )

        // Remove from local state
        this.documents = this.documents.filter(doc => doc.document_id !== documentId)
        this.totalDocuments -= 1
        
        // Refresh list if current page is now empty
        if (this.documents.length === 0 && this.currentPage > 1) {
          await this.fetchDocuments(this.currentPage - 1, this.pageSize)
        }
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Failed to delete document'
        throw error
      } finally {
        this.loading = false
      }
    },

    // Fetch collections
    async fetchCollections() {
      this.loading = true
      this.error = null

      try {
        const response = await axios.get(
          API_ENDPOINTS.documents.collections,
          {
            headers: this.getAuthHeader()
          }
        )

        this.collections = response.data.collections || []
        
        return response.data
      } catch (error) {
        this.error = error.response?.data?.message || 'Failed to fetch collections'
        throw error
      } finally {
        this.loading = false
      }
    },

    // Clear search results
    clearSearch() {
      this.searchResults = []
      this.lastQuery = ''
      this.searchTime = 0
    },

    // Clear error
    clearError() {
      this.error = null
    }
  }
})
