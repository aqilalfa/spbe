<template>
  <div class="documents-container">
    <div class="page-header">
      <h1>📋 My Documents</h1>
      <p>Manage your uploaded documents</p>
    </div>

    <!-- Error Message -->
    <div v-if="documentStore.error" class="error-message">
      ❌ {{ documentStore.error }}
      <button @click="documentStore.clearError" class="close-btn">×</button>
    </div>

    <!-- Documents Table -->
    <div class="table-container">
      <div class="table-header">
        <h2>All Documents ({{ filteredDocumentsCount }})</h2>
        <div class="table-actions">
          <div class="search-box">
            <input 
              v-model="searchQuery" 
              type="text" 
              placeholder="🔍 Search: spbe, perpres, arsitektur, 2018, permenpan..."
              class="search-input"
              @input="handleSearch"
            />
            <button v-if="searchQuery" @click="clearSearch" class="clear-search-btn">×</button>
          </div>
          <select v-model.number="pageSize" @change="handlePageSizeChange" class="page-size-select">
            <option :value="10">10 per page</option>
            <option :value="25">25 per page</option>
            <option :value="50">50 per page</option>
          </select>
        </div>
      </div>

      <div v-if="documentStore.loading" class="loading-state">
        <div class="spinner"></div>
        <p>Loading documents...</p>
      </div>

      <div v-else-if="filteredDocuments.length > 0" class="table-wrapper">
        <table class="documents-table">
          <thead>
            <tr>
              <th>📄 File</th>
              <th>Type</th>
              <th>Size</th>
              <th>Chunks</th>
              <th>Uploaded</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="doc in paginatedDocuments" :key="doc.document_id">
              <td class="file-cell">
                <span class="file-icon">{{ getFileIcon(doc.file_type) }}</span>
                <span class="file-name" v-html="highlightMatch(doc.filename)"></span>
              </td>
              <td>
                <span class="file-type-badge">{{ doc.file_type }}</span>
              </td>
              <td>{{ formatFileSize(doc.file_size) }}</td>
              <td>
                <span class="chunks-badge">{{ doc.chunks_count }}</span>
              </td>
              <td>{{ formatDate(doc.uploaded_at) }}</td>
              <td class="actions-cell">
                <button 
                  @click="viewDocument(doc.document_id)" 
                  class="action-btn view-btn"
                  title="View details"
                >
                  👁️
                </button>
                <button 
                  @click="confirmDelete(doc)" 
                  class="action-btn delete-btn"
                  title="Delete"
                >
                  🗑️
                </button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Pagination -->
        <div class="pagination">
          <button 
            @click="goToPage(currentPageLocal - 1)"
            :disabled="currentPageLocal === 1"
            class="page-btn"
          >
            ← Previous
          </button>

          <div class="page-numbers">
            <button
              v-for="page in visiblePagesLocal"
              :key="page"
              @click="goToPage(page)"
              :class="['page-btn', { active: page === currentPageLocal }]"
            >
              {{ page }}
            </button>
          </div>

          <button 
            @click="goToPage(currentPageLocal + 1)"
            :disabled="currentPageLocal === totalPagesLocal"
            class="page-btn"
          >
            Next →
          </button>
        </div>
      </div>

      <div v-else-if="searchQuery && filteredDocuments.length === 0" class="empty-state">
        <div class="empty-icon">🔍</div>
        <h3>No documents found</h3>
        <p>No documents match "{{ searchQuery }}"</p>
        <button @click="clearSearch" class="upload-btn">
          Clear Search
        </button>
      </div>

      <div v-else class="empty-state">
        <div class="empty-icon">📭</div>
        <h3>No documents yet</h3>
        <p>Upload your first document to get started</p>
        <button @click="$router.push('/documents/upload')" class="upload-btn">
          📤 Upload Document
        </button>
      </div>
    </div>

    <!-- Delete Confirmation Modal -->
    <div v-if="deleteModal.show" class="modal-overlay" @click="deleteModal.show = false">
      <div class="modal-content" @click.stop>
        <h3>🗑️ Delete Document?</h3>
        <p>Are you sure you want to delete this document?</p>
        <div class="doc-info">
          <strong>{{ deleteModal.document?.filename }}</strong>
          <p>This will permanently delete the document and all {{ deleteModal.document?.chunks_count }} chunks.</p>
        </div>
        <div class="modal-actions">
          <button @click="deleteModal.show = false" class="cancel-btn">Cancel</button>
          <button @click="performDelete" class="confirm-delete-btn">Delete</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useDocumentStore } from '../stores/document'

const router = useRouter()
const documentStore = useDocumentStore()

const pageSize = ref(10)
const searchQuery = ref('')
const currentPageLocal = ref(1)

const deleteModal = reactive({
  show: false,
  document: null
})

// Fungsi search SUPER SENSITIF - case insensitive, partial match
const filteredDocuments = computed(() => {
  if (!searchQuery.value.trim()) {
    return documentStore.documents || []
  }
  
  const query = searchQuery.value.toLowerCase().trim()
  
  return (documentStore.documents || []).filter(doc => {
    const filename = (doc.filename || '').toLowerCase()
    
    // Split query jadi kata-kata (untuk search "bssn 2025" jadi ["bssn", "2025"])
    const queryWords = query.split(/\s+/)
    
    // Dokumen match jika SEMUA kata ada di filename (AND logic)
    // Ganti ke ANY jika mau OR logic: queryWords.some()
    return queryWords.every(word => filename.includes(word))
  })
})

const filteredDocumentsCount = computed(() => filteredDocuments.value.length)

// Pagination untuk hasil filtered
const totalPagesLocal = computed(() => {
  return Math.ceil(filteredDocuments.value.length / pageSize.value) || 1
})

const paginatedDocuments = computed(() => {
  const start = (currentPageLocal.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredDocuments.value.slice(start, end)
})

const visiblePagesLocal = computed(() => {
  const total = totalPagesLocal.value
  const current = currentPageLocal.value
  const pages = []
  
  let start = Math.max(1, current - 2)
  let end = Math.min(total, current + 2)
  
  for (let i = start; i <= end; i++) {
    pages.push(i)
  }
  
  return pages
})

const handleSearch = () => {
  // Reset ke page 1 saat search
  currentPageLocal.value = 1
}

const clearSearch = () => {
  searchQuery.value = ''
  currentPageLocal.value = 1
}

// Highlight text yang match
const highlightMatch = (text) => {
  if (!searchQuery.value.trim()) return text
  
  const query = searchQuery.value.trim()
  const regex = new RegExp(`(${query})`, 'gi')
  
  return text.replace(regex, '<mark class="highlight">$1</mark>')
}

const visiblePages = computed(() => {
  const total = documentStore.totalPages
  const current = documentStore.currentPage
  const pages = []
  
  // Show max 5 page numbers
  let start = Math.max(1, current - 2)
  let end = Math.min(total, current + 2)
  
  for (let i = start; i <= end; i++) {
    pages.push(i)
  }
  
  return pages
})

const handlePageSizeChange = () => {
  currentPageLocal.value = 1
  documentStore.fetchDocuments(1, pageSize.value)
}

const goToPage = (page) => {
  if (page >= 1 && page <= totalPagesLocal.value) {
    currentPageLocal.value = page
  }
}

const getFileIcon = (fileType) => {
  const icons = {
    '.pdf': '📕',
    '.docx': '📘',
    '.doc': '📘',
    '.txt': '📄',
    '.md': '📝'
  }
  return icons[fileType] || '📄'
}

const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

const formatDate = (timestamp) => {
  const date = new Date(timestamp)
  return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

const viewDocument = (documentId) => {
  router.push(`/documents/${documentId}`)
}

const confirmDelete = (document) => {
  deleteModal.document = document
  deleteModal.show = true
}

const performDelete = async () => {
  try {
    await documentStore.deleteDocument(deleteModal.document.document_id)
    deleteModal.show = false
    deleteModal.document = null
  } catch (error) {
    console.error('Delete error:', error)
  }
}

onMounted(() => {
  documentStore.fetchDocuments(1, pageSize.value)
})
</script>

<style scoped>
.documents-container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 2rem;
}

.page-header {
  margin-bottom: 2rem;
}

.page-header h1 {
  font-size: 2rem;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.page-header p {
  color: #7f8c8d;
  font-size: 1.1rem;
}

.error-message {
  padding: 1rem 1.5rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  background: #ffe6e6;
  border: 1px solid #e74c3c;
  color: #c0392b;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  padding: 0 0.5rem;
  opacity: 0.6;
}

.close-btn:hover {
  opacity: 1;
}

.table-container {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  overflow: hidden;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #ecf0f1;
}

.table-header h2 {
  font-size: 1.25rem;
  color: #2c3e50;
}

.table-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
}

.search-input {
  width: 350px;
  padding: 0.6rem 2.5rem 0.6rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 0.95rem;
  transition: all 0.3s;
}

.search-input:focus {
  outline: none;
  border-color: #3498db;
  box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.1);
}

.clear-search-btn {
  position: absolute;
  right: 8px;
  background: none;
  border: none;
  font-size: 1.5rem;
  color: #95a5a6;
  cursor: pointer;
  padding: 0.25rem 0.5rem;
  transition: color 0.2s;
}

.clear-search-btn:hover {
  color: #e74c3c;
}

.page-size-select {
  padding: 0.5rem 1rem;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.95rem;
}

/* Highlight matched text */
.file-name :deep(mark.highlight) {
  background: #fff3cd;
  color: #856404;
  padding: 2px 4px;
  border-radius: 3px;
  font-weight: 600;
}

.loading-state {
  text-align: center;
  padding: 4rem 2rem;
}

.spinner {
  width: 50px;
  height: 50px;
  border: 4px solid #ecf0f1;
  border-top: 4px solid #3498db;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 1rem;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.table-wrapper {
  overflow-x: auto;
}

.documents-table {
  width: 100%;
  border-collapse: collapse;
}

.documents-table thead {
  background: #f8f9fa;
}

.documents-table th {
  text-align: left;
  padding: 1rem;
  font-weight: 600;
  color: #2c3e50;
  font-size: 0.9rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.documents-table td {
  padding: 1rem;
  border-top: 1px solid #ecf0f1;
  color: #2c3e50;
}

.documents-table tbody tr:hover {
  background: #f8f9fa;
}

.file-cell {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.file-icon {
  font-size: 1.5rem;
}

.file-name {
  font-weight: 500;
}

.file-type-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  background: #ecf0f1;
  border-radius: 12px;
  font-size: 0.85rem;
  font-weight: 500;
  color: #7f8c8d;
}

.chunks-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  background: #e3f2fd;
  color: #1976d2;
  border-radius: 12px;
  font-size: 0.85rem;
  font-weight: 600;
}

.actions-cell {
  display: flex;
  gap: 0.5rem;
}

.action-btn {
  padding: 0.5rem 0.75rem;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1.1rem;
  transition: all 0.2s;
}

.view-btn {
  background: #e3f2fd;
}

.view-btn:hover {
  background: #3498db;
  transform: scale(1.1);
}

.delete-btn {
  background: #ffe6e6;
}

.delete-btn:hover {
  background: #e74c3c;
  transform: scale(1.1);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.5rem;
  padding: 1.5rem;
  border-top: 1px solid #ecf0f1;
}

.page-numbers {
  display: flex;
  gap: 0.25rem;
}

.page-btn {
  padding: 0.5rem 1rem;
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  color: #2c3e50;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  background: #f8f9fa;
  border-color: #3498db;
}

.page-btn.active {
  background: #3498db;
  color: white;
  border-color: #3498db;
}

.page-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: 4rem 2rem;
}

.empty-icon {
  font-size: 5rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-state h3 {
  font-size: 1.5rem;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.empty-state p {
  color: #7f8c8d;
  margin-bottom: 1.5rem;
}

.upload-btn {
  padding: 0.75rem 1.5rem;
  background: #3498db;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1rem;
  transition: background 0.3s;
}

.upload-btn:hover {
  background: #2980b9;
}

/* Modal */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 2rem;
  border-radius: 12px;
  max-width: 500px;
  width: 90%;
}

.modal-content h3 {
  font-size: 1.5rem;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.doc-info {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
}

.doc-info strong {
  color: #2c3e50;
  display: block;
  margin-bottom: 0.5rem;
}

.doc-info p {
  color: #7f8c8d;
  font-size: 0.9rem;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
  margin-top: 1.5rem;
}

.cancel-btn,
.confirm-delete-btn {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.2s;
}

.cancel-btn {
  background: #ecf0f1;
  color: #2c3e50;
}

.cancel-btn:hover {
  background: #bdc3c7;
}

.confirm-delete-btn {
  background: #e74c3c;
  color: white;
}

.confirm-delete-btn:hover {
  background: #c0392b;
}

@media (max-width: 768px) {
  .documents-container {
    padding: 1rem;
  }

  .table-header {
    flex-direction: column;
    gap: 1rem;
    align-items: flex-start;
  }

  .documents-table {
    font-size: 0.85rem;
  }

  .documents-table th,
  .documents-table td {
    padding: 0.75rem 0.5rem;
  }

  .pagination {
    flex-wrap: wrap;
  }
}
</style>
