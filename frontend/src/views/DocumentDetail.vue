<template>
  <div class="document-detail-container">
    <!-- Loading State -->
    <div v-if="documentStore.loading" class="loading-state">
      <div class="spinner"></div>
      <p>Loading document details...</p>
    </div>

    <!-- Error State -->
    <div v-else-if="documentStore.error" class="error-container">
      <div class="error-icon">❌</div>
      <h2>Failed to Load Document</h2>
      <p>{{ documentStore.error }}</p>
      <button @click="$router.back()" class="back-btn">← Go Back</button>
    </div>

    <!-- Document Content -->
    <div v-else-if="document" class="document-content">
      <!-- Header -->
      <div class="document-header">
        <button @click="$router.back()" class="back-button">
          ← Back
        </button>
        <div class="header-info">
          <h1>{{ document.filename }}</h1>
          <div class="meta-info">
            <span class="meta-item">
              <span class="icon">📄</span>
              {{ document.file_type.toUpperCase() }}
            </span>
            <span class="meta-item">
              <span class="icon">💾</span>
              {{ formatFileSize(document.file_size) }}
            </span>
            <span class="meta-item">
              <span class="icon">📦</span>
              {{ document.chunks_count }} chunks
            </span>
            <span class="meta-item">
              <span class="icon">📅</span>
              {{ formatDate(document.uploaded_at) }}
            </span>
          </div>
        </div>
      </div>

      <!-- Document ID Info -->
      <div class="info-card">
        <div class="info-row">
          <span class="label">Document ID:</span>
          <code class="code-text">{{ document.document_id }}</code>
        </div>
        <div class="info-row" v-if="document.collection">
          <span class="label">Collection:</span>
          <code class="code-text">{{ document.collection }}</code>
        </div>
      </div>

      <!-- Full Content Section -->
      <div class="content-section">
        <div class="section-header">
          <h2>📄 Full Document Content</h2>
          <button @click="copyContent" class="copy-btn" :class="{ copied: copied }">
            {{ copied ? '✓ Copied!' : '📋 Copy' }}
          </button>
        </div>
        
        <div class="content-box">
          <pre class="content-text">{{ document.content }}</pre>
        </div>
      </div>

      <!-- Chunks Section -->
      <div class="chunks-section">
        <h2>🧩 Document Chunks ({{ document.chunks.length }})</h2>
        <p class="chunks-description">
          This document has been split into {{ document.chunks.length }} chunks for efficient semantic search.
        </p>

        <div class="chunks-list">
          <div 
            v-for="(chunk, index) in document.chunks" 
            :key="chunk.chunk_id"
            class="chunk-card"
          >
            <div class="chunk-header">
              <span class="chunk-number">Chunk #{{ index + 1 }}</span>
              <span class="chunk-id">ID: {{ chunk.chunk_id }}</span>
            </div>
            
            <div class="chunk-content">
              <pre>{{ chunk.text }}</pre>
            </div>

            <div class="chunk-footer">
              <span class="chunk-meta">
                {{ chunk.text.length }} characters
              </span>
              <button @click="copyChunk(chunk.text, index)" class="copy-chunk-btn">
                {{ copiedChunkIndex === index ? '✓ Copied' : '📋 Copy' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Actions -->
      <div class="actions-bar">
        <button @click="handleDelete" class="delete-btn" :disabled="deleting">
          <span v-if="deleting">⏳ Deleting...</span>
          <span v-else>🗑️ Delete Document</span>
        </button>
        <button @click="$router.push('/documents/search')" class="search-btn">
          🔍 Search Documents
        </button>
      </div>
    </div>

    <!-- Delete Confirmation Modal -->
    <div v-if="showDeleteModal" class="modal-overlay" @click="showDeleteModal = false">
      <div class="modal-content" @click.stop>
        <h3>⚠️ Confirm Delete</h3>
        <p>Are you sure you want to delete <strong>{{ document?.filename }}</strong>?</p>
        <p class="warning-text">This will permanently remove the document and all its chunks from the database.</p>
        <div class="modal-actions">
          <button @click="showDeleteModal = false" class="cancel-btn">Cancel</button>
          <button @click="confirmDelete" class="confirm-delete-btn">Delete</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDocumentStore } from '../stores/document'

const route = useRoute()
const router = useRouter()
const documentStore = useDocumentStore()

const documentId = route.params.id
const copied = ref(false)
const copiedChunkIndex = ref(null)
const showDeleteModal = ref(false)
const deleting = ref(false)

const document = computed(() => documentStore.currentDocument)

onMounted(async () => {
  await documentStore.fetchDocumentDetails(documentId)
})

// Format file size
const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

// Format date
const formatDate = (dateString) => {
  const date = new Date(dateString)
  return date.toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// Copy full content
const copyContent = async () => {
  try {
    await navigator.clipboard.writeText(document.value.content)
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch (err) {
    console.error('Failed to copy:', err)
  }
}

// Copy chunk
const copyChunk = async (text, index) => {
  try {
    await navigator.clipboard.writeText(text)
    copiedChunkIndex.value = index
    setTimeout(() => {
      copiedChunkIndex.value = null
    }, 2000)
  } catch (err) {
    console.error('Failed to copy chunk:', err)
  }
}

// Handle delete
const handleDelete = () => {
  showDeleteModal.value = true
}

const confirmDelete = async () => {
  deleting.value = true
  try {
    await documentStore.deleteDocument(documentId)
    showDeleteModal.value = false
    router.push('/documents')
  } catch (error) {
    console.error('Delete failed:', error)
    alert('Failed to delete document')
  } finally {
    deleting.value = false
  }
}
</script>

<style scoped>
.document-detail-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 24px;
}

/* Loading State */
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  gap: 16px;
}

.spinner {
  width: 48px;
  height: 48px;
  border: 4px solid #e5e7eb;
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Error State */
.error-container {
  text-align: center;
  padding: 48px 24px;
}

.error-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.error-container h2 {
  font-size: 24px;
  color: #dc2626;
  margin-bottom: 8px;
}

.error-container p {
  color: #6b7280;
  margin-bottom: 24px;
}

.back-btn {
  padding: 12px 24px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 16px;
  transition: background 0.2s;
}

.back-btn:hover {
  background: #2563eb;
}

/* Document Header */
.document-header {
  margin-bottom: 24px;
}

.back-button {
  background: #f3f4f6;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  color: #374151;
  margin-bottom: 16px;
  transition: background 0.2s;
}

.back-button:hover {
  background: #e5e7eb;
}

.header-info h1 {
  font-size: 28px;
  color: #111827;
  margin-bottom: 12px;
  word-break: break-word;
}

.meta-info {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #6b7280;
  font-size: 14px;
}

.meta-item .icon {
  font-size: 16px;
}

/* Info Card */
.info-card {
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 24px;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.info-row:last-child {
  margin-bottom: 0;
}

.label {
  font-weight: 600;
  color: #374151;
  min-width: 120px;
}

.code-text {
  background: #1f2937;
  color: #10b981;
  padding: 4px 8px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 13px;
}

/* Content Section */
.content-section {
  margin-bottom: 32px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h2 {
  font-size: 20px;
  color: #111827;
}

.copy-btn {
  padding: 8px 16px;
  background: #10b981;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.copy-btn:hover {
  background: #059669;
}

.copy-btn.copied {
  background: #6b7280;
}

.content-box {
  background: #1f2937;
  border-radius: 8px;
  padding: 20px;
  overflow-x: auto;
  max-height: 600px;
  overflow-y: auto;
}

.content-text {
  color: #e5e7eb;
  font-family: 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

/* Chunks Section */
.chunks-section {
  margin-bottom: 32px;
}

.chunks-section h2 {
  font-size: 20px;
  color: #111827;
  margin-bottom: 8px;
}

.chunks-description {
  color: #6b7280;
  font-size: 14px;
  margin-bottom: 20px;
}

.chunks-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chunk-card {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  transition: box-shadow 0.2s;
}

.chunk-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.chunk-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #e5e7eb;
}

.chunk-number {
  font-weight: 600;
  color: #3b82f6;
  font-size: 14px;
}

.chunk-id {
  font-size: 12px;
  color: #9ca3af;
  font-family: monospace;
}

.chunk-content {
  background: #f9fafb;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 12px;
  max-height: 300px;
  overflow-y: auto;
}

.chunk-content pre {
  margin: 0;
  font-family: 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.5;
  color: #374151;
  white-space: pre-wrap;
  word-break: break-word;
}

.chunk-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chunk-meta {
  font-size: 12px;
  color: #9ca3af;
}

.copy-chunk-btn {
  padding: 6px 12px;
  background: #f3f4f6;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: #374151;
  transition: all 0.2s;
}

.copy-chunk-btn:hover {
  background: #e5e7eb;
}

/* Actions Bar */
.actions-bar {
  display: flex;
  gap: 12px;
  padding: 20px 0;
  border-top: 1px solid #e5e7eb;
}

.delete-btn {
  padding: 12px 24px;
  background: #dc2626;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.2s;
}

.delete-btn:hover:not(:disabled) {
  background: #b91c1c;
}

.delete-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.search-btn {
  padding: 12px 24px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.2s;
}

.search-btn:hover {
  background: #2563eb;
}

/* Modal */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 24px;
  border-radius: 12px;
  max-width: 480px;
  width: 90%;
}

.modal-content h3 {
  font-size: 20px;
  color: #111827;
  margin-bottom: 12px;
}

.modal-content p {
  color: #6b7280;
  margin-bottom: 8px;
  line-height: 1.5;
}

.warning-text {
  color: #dc2626;
  font-size: 14px;
  font-weight: 500;
}

.modal-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.cancel-btn {
  flex: 1;
  padding: 10px;
  background: #f3f4f6;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  color: #374151;
  transition: background 0.2s;
}

.cancel-btn:hover {
  background: #e5e7eb;
}

.confirm-delete-btn {
  flex: 1;
  padding: 10px;
  background: #dc2626;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.2s;
}

.confirm-delete-btn:hover {
  background: #b91c1c;
}

/* Responsive */
@media (max-width: 768px) {
  .document-detail-container {
    padding: 16px;
  }

  .header-info h1 {
    font-size: 22px;
  }

  .meta-info {
    flex-direction: column;
    gap: 8px;
  }

  .section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .actions-bar {
    flex-direction: column;
  }

  .modal-actions {
    flex-direction: column;
  }
}
</style>
