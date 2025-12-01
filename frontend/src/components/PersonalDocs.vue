<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()

const personalDocs = ref([])
const loading = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)

const emit = defineEmits(['uploaded', 'deleted'])

// File upload
const handleFileUpload = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  
  // Validate size (10MB max)
  if (file.size > 10 * 1024 * 1024) {
    alert('File size exceeds 10MB limit')
    return
  }
  
  // Validate type
  const allowedTypes = ['pdf', 'docx', 'doc', 'txt', 'md', 'jpg', 'jpeg', 'png']
  const ext = file.name.split('.').pop().toLowerCase()
  
  if (!allowedTypes.includes(ext)) {
    alert(`File type .${ext} not supported`)
    return
  }
  
  try {
    uploading.value = true
    uploadProgress.value = 0
    
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await fetch('http://localhost:5000/api/v1/personal-docs/upload', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${authStore.token}`
      },
      body: formData
    })
    
    if (!response.ok) {
      throw new Error('Upload failed')
    }
    
    const result = await response.json()
    
    uploadProgress.value = 100
    
    // Refresh list
    await loadPersonalDocs()
    emit('uploaded', result.data)
    
    // Reset input
    event.target.value = ''
    
  } catch (error) {
    console.error('Upload error:', error)
    alert('Failed to upload file')
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

// Load personal documents
const loadPersonalDocs = async () => {
  try {
    loading.value = true
    
    const response = await fetch('http://localhost:5000/api/v1/personal-docs/list', {
      headers: {
        'Authorization': `Bearer ${authStore.token}`
      }
    })
    
    if (!response.ok) {
      throw new Error('Failed to load documents')
    }
    
    const result = await response.json()
    personalDocs.value = result.data || []
    
  } catch (error) {
    console.error('Load error:', error)
  } finally {
    loading.value = false
  }
}

// Delete document
const deleteDocument = async (documentId) => {
  if (!confirm('Delete this personal document?')) return
  
  try {
    const response = await fetch(`http://localhost:5000/api/v1/personal-docs/${documentId}`, {
      method: 'DELETE',
      headers: {
        'Authorization': `Bearer ${authStore.token}`
      }
    })
    
    if (!response.ok) {
      throw new Error('Delete failed')
    }
    
    await loadPersonalDocs()
    emit('deleted', documentId)
    
  } catch (error) {
    console.error('Delete error:', error)
    alert('Failed to delete document')
  }
}

// Format file size
const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// Format date
const formatDate = (isoString) => {
  const date = new Date(isoString)
  return date.toLocaleString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// Get file icon
const getFileIcon = (fileType) => {
  const icons = {
    '.pdf': '📕',
    '.docx': '📘',
    '.doc': '📘',
    '.txt': '📄',
    '.md': '📝',
    '.jpg': '🖼️',
    '.jpeg': '🖼️',
    '.png': '🖼️'
  }
  return icons[fileType] || '📄'
}

onMounted(() => {
  loadPersonalDocs()
})
</script>

<template>
  <div class="personal-docs">
    <div class="personal-docs-header">
      <div class="header-title">
        <h3>📎 Personal Files</h3>
        <span class="doc-count">{{ personalDocs.length }} file(s)</span>
      </div>
      <p class="header-hint">⚠️ Only visible to you • Used in chat queries</p>
    </div>

    <!-- Upload Button -->
    <div class="upload-section">
      <input 
        type="file" 
        id="personal-file-upload"
        accept=".pdf,.docx,.doc,.txt,.md,.jpg,.jpeg,.png"
        @change="handleFileUpload"
        style="display: none"
        :disabled="uploading"
      />
      <label for="personal-file-upload" class="upload-btn" :class="{ uploading }">
        <span v-if="!uploading">📤 Upload File</span>
        <span v-else>⏳ Uploading {{ uploadProgress }}%...</span>
      </label>
      <p class="upload-hint">Max 10MB • PDF, Word, TXT, Image</p>
    </div>

    <!-- Documents List -->
    <div class="docs-list">
      <div v-if="loading" class="loading-state">
        <div class="spinner"></div>
        <p>Loading files...</p>
      </div>

      <div v-else-if="personalDocs.length === 0" class="empty-state">
        <div class="empty-icon">📭</div>
        <p>No personal files yet</p>
        <p class="empty-hint">Upload files to use in your chat</p>
      </div>

      <div 
        v-for="doc in personalDocs" 
        :key="doc.document_id"
        class="doc-item"
      >
        <div class="doc-icon">
          {{ getFileIcon(doc.file_type) }}
        </div>
        <div class="doc-info">
          <div class="doc-name">{{ doc.filename }}</div>
          <div class="doc-meta">
            <span class="doc-size">{{ formatFileSize(doc.file_size) }}</span>
            <span class="doc-sep">•</span>
            <span class="doc-chunks">{{ doc.chunks_count }} chunks</span>
            <span class="doc-sep">•</span>
            <span class="doc-date">{{ formatDate(doc.created_at) }}</span>
          </div>
        </div>
        <button 
          class="delete-btn"
          @click="deleteDocument(doc.document_id)"
          title="Delete file"
        >
          🗑️
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.personal-docs {
  background: #fffbeb;
  border: 2px solid #fbbf24;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
}

.personal-docs-header {
  margin-bottom: 12px;
}

.header-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.header-title h3 {
  margin: 0;
  font-size: 16px;
  color: #92400e;
}

.doc-count {
  font-size: 12px;
  color: #92400e;
  background: #fef3c7;
  padding: 2px 8px;
  border-radius: 12px;
  font-weight: 600;
}

.header-hint {
  margin: 0;
  font-size: 12px;
  color: #92400e;
  opacity: 0.8;
}

/* Upload Section */
.upload-section {
  margin-bottom: 12px;
  text-align: center;
}

.upload-btn {
  display: inline-block;
  padding: 10px 20px;
  background: #f59e0b;
  color: white;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.2s;
}

.upload-btn:hover:not(.uploading) {
  background: #d97706;
  transform: translateY(-1px);
}

.upload-btn.uploading {
  background: #9ca3af;
  cursor: not-allowed;
}

.upload-hint {
  margin: 8px 0 0 0;
  font-size: 11px;
  color: #92400e;
  opacity: 0.7;
}

/* Docs List */
.docs-list {
  max-height: 300px;
  overflow-y: auto;
}

.loading-state,
.empty-state {
  text-align: center;
  padding: 24px;
  color: #92400e;
}

.spinner {
  width: 24px;
  height: 24px;
  border: 3px solid #fef3c7;
  border-top-color: #f59e0b;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto 8px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-icon {
  font-size: 32px;
  margin-bottom: 8px;
  opacity: 0.5;
}

.empty-hint {
  font-size: 11px;
  opacity: 0.7;
  margin-top: 4px;
}

/* Doc Item */
.doc-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  background: white;
  border-radius: 8px;
  margin-bottom: 6px;
  border: 1px solid #fbbf24;
  transition: all 0.2s;
}

.doc-item:hover {
  box-shadow: 0 2px 8px rgba(251, 191, 36, 0.2);
}

.doc-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.doc-info {
  flex: 1;
  min-width: 0;
}

.doc-name {
  font-size: 13px;
  font-weight: 600;
  color: #92400e;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-bottom: 4px;
}

.doc-meta {
  font-size: 11px;
  color: #92400e;
  opacity: 0.7;
  display: flex;
  gap: 6px;
  align-items: center;
}

.doc-sep {
  opacity: 0.5;
}

.delete-btn {
  background: transparent;
  border: none;
  padding: 6px;
  cursor: pointer;
  font-size: 16px;
  opacity: 0.6;
  transition: all 0.2s;
  flex-shrink: 0;
}

.delete-btn:hover {
  opacity: 1;
  transform: scale(1.1);
}

/* Scrollbar */
.docs-list::-webkit-scrollbar {
  width: 6px;
}

.docs-list::-webkit-scrollbar-track {
  background: #fef3c7;
  border-radius: 3px;
}

.docs-list::-webkit-scrollbar-thumb {
  background: #fbbf24;
  border-radius: 3px;
}

.docs-list::-webkit-scrollbar-thumb:hover {
  background: #f59e0b;
}
</style>
