<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import axios from 'axios'

const router = useRouter()
const authStore = useAuthStore()

// State
const file = ref(null)
const fileName = ref('')
const uploading = ref(false)
const error = ref(null)

// Preview state
const previewData = ref(null)
const chunks = ref([])
const currentChunkIndex = ref(0)
const editedChunks = ref({})
const saving = ref(false)

const API_BASE_URL = 'http://localhost:5000/api/v1'

const getHeaders = () => ({
  'Authorization': `Bearer ${authStore.token}`
})

// Computed
const currentChunk = computed(() => {
  if (chunks.value.length === 0) return null
  const chunk = chunks.value[currentChunkIndex.value]
  
  // Get edited version if exists
  if (editedChunks.value[chunk.index] !== undefined) {
    return {
      ...chunk,
      text: editedChunks.value[chunk.index]
    }
  }
  
  return chunk
})

const totalChunks = computed(() => chunks.value.length)
const hasNext = computed(() => currentChunkIndex.value < totalChunks.value - 1)
const hasPrev = computed(() => currentChunkIndex.value > 0)
const hasEdits = computed(() => Object.keys(editedChunks.value).length > 0)

// File handling
const handleFileSelect = (event) => {
  const selectedFile = event.target.files[0]
  if (selectedFile) {
    file.value = selectedFile
    fileName.value = selectedFile.name
    error.value = null
  }
}

const handleDrop = (event) => {
  event.preventDefault()
  const droppedFile = event.dataTransfer.files[0]
  if (droppedFile) {
    file.value = droppedFile
    fileName.value = droppedFile.name
    error.value = null
  }
}

const handleDragOver = (event) => {
  event.preventDefault()
}

// Upload for preview
const uploadForPreview = async () => {
  if (!file.value) {
    error.value = 'Pilih file terlebih dahulu'
    return
  }

  uploading.value = true
  error.value = null

  try {
    const formData = new FormData()
    formData.append('file', file.value)

    const response = await axios.post(`${API_BASE_URL}/documents/upload`, formData, {
      headers: {
        ...getHeaders(),
        'Content-Type': 'multipart/form-data'
      }
    })

    if (response.data) {
      previewData.value = response.data
      chunks.value = response.data.chunks || []
      currentChunkIndex.value = 0
      editedChunks.value = {}
      
      console.log('Preview loaded:', response.data)
    }

  } catch (err) {
    console.error('Upload error:', err)
    error.value = err.response?.data?.detail || 'Gagal mengupload file'
  } finally {
    uploading.value = false
  }
}

// Chunk navigation
const nextChunk = () => {
  if (hasNext.value) {
    currentChunkIndex.value++
  }
}

const prevChunk = () => {
  if (hasPrev.value) {
    currentChunkIndex.value--
  }
}

const goToChunk = (index) => {
  if (index >= 0 && index < totalChunks.value) {
    currentChunkIndex.value = index
  }
}

// Chunk editing
const updateChunkText = (newText) => {
  const chunk = chunks.value[currentChunkIndex.value]
  editedChunks.value[chunk.index] = newText
}

const deleteChunk = (index) => {
  if (confirm(`Hapus chunk ${index + 1}?`)) {
    chunks.value.splice(index, 1)
    
    // Adjust current index if needed
    if (currentChunkIndex.value >= chunks.value.length) {
      currentChunkIndex.value = Math.max(0, chunks.value.length - 1)
    }
    
    // Update chunk indices
    chunks.value.forEach((chunk, i) => {
      chunk.index = i
    })
  }
}

const addNewChunk = () => {
  const newIndex = chunks.value.length
  chunks.value.push({
    index: newIndex,
    text: 'Teks chunk baru...',
    char_count: 21,
    metadata: {}
  })
  currentChunkIndex.value = newIndex
}

const mergeWithNext = () => {
  if (!hasNext.value) return
  
  const current = chunks.value[currentChunkIndex.value]
  const next = chunks.value[currentChunkIndex.value + 1]
  
  // Get edited text or original
  const currentText = editedChunks.value[current.index] || current.text
  const nextText = editedChunks.value[next.index] || next.text
  
  // Merge
  const mergedText = `${currentText}\n\n${nextText}`
  
  // Update current chunk
  editedChunks.value[current.index] = mergedText
  
  // Remove next chunk
  chunks.value.splice(currentChunkIndex.value + 1, 1)
  
  // Update indices
  chunks.value.forEach((chunk, i) => {
    chunk.index = i
  })
}

// Save to knowledge base
const saveToKnowledgeBase = async () => {
  if (chunks.value.length === 0) {
    error.value = 'Tidak ada chunks untuk disimpan'
    return
  }

  saving.value = true
  error.value = null

  try {
    // Prepare edited chunks
    const chunksToSave = chunks.value.map(chunk => ({
      index: chunk.index,
      text: editedChunks.value[chunk.index] || chunk.text
    }))

    const payload = {
      temp_id: previewData.value.temp_id,
      filename: previewData.value.filename,
      title: previewData.value.filename,
      chunks: chunksToSave
    }

    console.log('Saving chunks:', payload)

    const response = await axios.post(`${API_BASE_URL}/documents/save-chunks`, payload, {
      headers: getHeaders()
    })

    console.log('Save response:', response.data)

    // Success!
    alert(`✅ Berhasil menyimpan ${response.data.chunks_saved} chunks ke knowledge base!`)
    
    // Redirect to documents list
    router.push('/documents')

  } catch (err) {
    console.error('Save error:', err)
    error.value = err.response?.data?.detail || 'Gagal menyimpan ke knowledge base'
  } finally {
    saving.value = false
  }
}

const cancel = () => {
  if (hasEdits.value) {
    if (confirm('Ada perubahan yang belum disimpan. Yakin ingin membatalkan?')) {
      router.push('/documents')
    }
  } else {
    router.push('/documents')
  }
}
</script>

<template>
  <div class="upload-preview">
    <div class="container">
      <!-- Header -->
      <div class="header">
        <h1>📄 Upload & Edit Chunks</h1>
        <p>Review dan edit chunks sebelum menyimpan ke knowledge base</p>
      </div>

      <!-- Step 1: Upload File -->
      <div v-if="!previewData" class="upload-section">
        <div 
          class="upload-area"
          @drop="handleDrop"
          @dragover="handleDragOver"
        >
          <input
            type="file"
            id="file-input"
            accept=".pdf,.txt,.md,.docx"
            @change="handleFileSelect"
            style="display: none"
          />
          
          <div class="upload-content">
            <div class="upload-icon">📤</div>
            <h3>Drop file atau klik untuk upload</h3>
            <p>Supported: PDF, TXT, MD, DOCX</p>
            
            <label for="file-input" class="upload-btn">
              Pilih File
            </label>
            
            <div v-if="fileName" class="selected-file">
              <span class="file-icon">📄</span>
              <span class="file-name">{{ fileName }}</span>
            </div>
          </div>
        </div>

        <button
          v-if="file"
          @click="uploadForPreview"
          :disabled="uploading"
          class="btn-primary btn-large"
        >
          <span v-if="uploading">⏳ Processing...</span>
          <span v-else>🚀 Upload & Preview Chunks</span>
        </button>

        <div v-if="error" class="error-message">
          {{ error }}
        </div>
      </div>

      <!-- Step 2: Preview & Edit Chunks -->
      <div v-else class="preview-section">
        <!-- Document Info -->
        <div class="document-info">
          <div class="info-item">
            <span class="label">File:</span>
            <span class="value">{{ previewData.filename }}</span>
          </div>
          <div class="info-item">
            <span class="label">Size:</span>
            <span class="value">{{ (previewData.file_size / 1024).toFixed(2) }} KB</span>
          </div>
          <div class="info-item">
            <span class="label">Total Chunks:</span>
            <span class="value">{{ totalChunks }}</span>
          </div>
          <div v-if="hasEdits" class="info-item edited">
            <span class="label">Status:</span>
            <span class="value">⚠️ Ada perubahan</span>
          </div>
        </div>

        <!-- Chunk Editor -->
        <div v-if="currentChunk" class="chunk-editor">
          <div class="editor-header">
            <h3>Chunk {{ currentChunkIndex + 1 }} / {{ totalChunks }}</h3>
            <div class="chunk-actions">
              <button
                @click="deleteChunk(currentChunkIndex)"
                class="btn-danger btn-small"
                title="Delete chunk"
              >
                🗑️ Delete
              </button>
              <button
                v-if="hasNext"
                @click="mergeWithNext"
                class="btn-secondary btn-small"
                title="Merge with next chunk"
              >
                🔗 Merge Next
              </button>
            </div>
          </div>

          <div class="editor-body">
            <textarea
              :value="currentChunk.text"
              @input="updateChunkText($event.target.value)"
              class="chunk-textarea"
              placeholder="Edit chunk text..."
              rows="15"
            ></textarea>
            
            <div class="char-count">
              {{ currentChunk.text.length }} characters
            </div>
          </div>

          <div class="editor-navigation">
            <button
              @click="prevChunk"
              :disabled="!hasPrev"
              class="btn-secondary"
            >
              ← Previous
            </button>
            
            <div class="chunk-indicator">
              <span
                v-for="(chunk, index) in chunks"
                :key="index"
                @click="goToChunk(index)"
                :class="['chunk-dot', { 
                  'active': index === currentChunkIndex,
                  'edited': editedChunks[chunk.index] !== undefined
                }]"
                :title="`Chunk ${index + 1}`"
              ></span>
            </div>
            
            <button
              @click="nextChunk"
              :disabled="!hasNext"
              class="btn-secondary"
            >
              Next →
            </button>
          </div>
        </div>

        <!-- Actions -->
        <div class="action-buttons">
          <button
            @click="addNewChunk"
            class="btn-secondary"
          >
            ➕ Add New Chunk
          </button>

          <div class="spacer"></div>

          <button
            @click="cancel"
            class="btn-secondary"
          >
            ✖️ Cancel
          </button>

          <button
            @click="saveToKnowledgeBase"
            :disabled="saving || chunks.length === 0"
            class="btn-primary btn-large"
          >
            <span v-if="saving">⏳ Saving...</span>
            <span v-else>💾 Simpan ke Knowledge Base</span>
          </button>
        </div>

        <div v-if="error" class="error-message">
          {{ error }}
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.upload-preview {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
}

.container {
  max-width: 1000px;
  margin: 0 auto;
}

/* Header */
.header {
  text-align: center;
  color: white;
  margin-bottom: 2rem;
}

.header h1 {
  font-size: 2rem;
  margin: 0 0 0.5rem 0;
  font-weight: 700;
}

.header p {
  font-size: 1rem;
  opacity: 0.9;
  margin: 0;
}

/* Upload Section */
.upload-section {
  background: white;
  border-radius: 20px;
  padding: 3rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.upload-area {
  border: 3px dashed #667eea;
  border-radius: 16px;
  padding: 3rem;
  text-align: center;
  transition: all 0.3s;
  cursor: pointer;
  margin-bottom: 2rem;
}

.upload-area:hover {
  border-color: #5568d3;
  background: #f7f9ff;
}

.upload-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
}

.upload-icon {
  font-size: 4rem;
}

.upload-content h3 {
  margin: 0;
  font-size: 1.3rem;
  color: #2d3748;
}

.upload-content p {
  margin: 0;
  color: #718096;
  font-size: 0.9rem;
}

.upload-btn {
  padding: 0.75rem 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: inline-block;
}

.upload-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.selected-file {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.75rem 1.5rem;
  background: #f7fafc;
  border-radius: 8px;
  font-weight: 500;
  color: #2d3748;
}

.file-icon {
  font-size: 1.5rem;
}

/* Preview Section */
.preview-section {
  background: white;
  border-radius: 20px;
  padding: 2.5rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.document-info {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
  padding: 1.5rem;
  background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
  border-radius: 12px;
  margin-bottom: 2rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.info-item.edited {
  color: #e53e3e;
  font-weight: 600;
}

.info-item .label {
  font-size: 0.85rem;
  color: #718096;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.info-item .value {
  font-size: 1.1rem;
  color: #2d3748;
  font-weight: 600;
}

/* Chunk Editor */
.chunk-editor {
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 2rem;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.25rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.editor-header h3 {
  margin: 0;
  font-size: 1.1rem;
}

.chunk-actions {
  display: flex;
  gap: 0.5rem;
}

.editor-body {
  padding: 1.5rem;
  background: #f7fafc;
}

.chunk-textarea {
  width: 100%;
  padding: 1rem;
  border: 2px solid #e2e8f0;
  border-radius: 8px;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  font-size: 0.95rem;
  line-height: 1.6;
  resize: vertical;
  transition: border-color 0.2s;
}

.chunk-textarea:focus {
  outline: none;
  border-color: #667eea;
}

.char-count {
  margin-top: 0.5rem;
  text-align: right;
  font-size: 0.85rem;
  color: #718096;
}

.editor-navigation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.25rem;
  background: white;
  border-top: 2px solid #e2e8f0;
}

.chunk-indicator {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  max-width: 400px;
  overflow-x: auto;
  padding: 0.5rem;
}

.chunk-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #cbd5e0;
  cursor: pointer;
  transition: all 0.2s;
}

.chunk-dot:hover {
  transform: scale(1.3);
  background: #667eea;
}

.chunk-dot.active {
  background: #667eea;
  transform: scale(1.5);
}

.chunk-dot.edited {
  background: #f6ad55;
  box-shadow: 0 0 0 2px white, 0 0 0 4px #f6ad55;
}

/* Action Buttons */
.action-buttons {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  align-items: center;
}

.spacer {
  flex: 1;
}

/* Buttons */
.btn-primary,
.btn-secondary,
.btn-danger {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.95rem;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  background: #edf2f7;
  color: #2d3748;
}

.btn-secondary:hover:not(:disabled) {
  background: #e2e8f0;
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-danger {
  background: #feb2b2;
  color: #742a2a;
}

.btn-danger:hover {
  background: #fc8181;
}

.btn-small {
  padding: 0.5rem 1rem;
  font-size: 0.85rem;
}

.btn-large {
  padding: 1rem 2rem;
  font-size: 1rem;
}

/* Error Message */
.error-message {
  padding: 1rem;
  background: #fed7d7;
  color: #742a2a;
  border-radius: 8px;
  margin-top: 1rem;
  font-weight: 500;
}

/* Responsive */
@media (max-width: 768px) {
  .upload-preview {
    padding: 1rem;
  }

  .header h1 {
    font-size: 1.5rem;
  }

  .upload-section,
  .preview-section {
    padding: 1.5rem;
  }

  .document-info {
    grid-template-columns: 1fr;
  }

  .editor-header {
    flex-direction: column;
    gap: 1rem;
    align-items: flex-start;
  }

  .editor-navigation {
    flex-direction: column;
    gap: 1rem;
  }

  .chunk-indicator {
    max-width: 100%;
  }

  .action-buttons {
    flex-direction: column;
    width: 100%;
  }

  .action-buttons button {
    width: 100%;
  }

  .spacer {
    display: none;
  }
}
</style>

