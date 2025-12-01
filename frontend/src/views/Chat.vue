<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useChatStore } from '../stores/chat'
import { useAuthStore } from '../stores/auth'
import { marked } from 'marked'
import axios from 'axios'

// Configure marked options
marked.setOptions({
  breaks: true, // Support line breaks
  gfm: true,    // GitHub Flavored Markdown
  headerIds: false,
  mangle: false
})

const router = useRouter()
const route = useRoute()
const chatStore = useChatStore()
const authStore = useAuthStore()

// Refs
const messageInput = ref('')
const messagesContainer = ref(null)
const showSources = ref(true)
const selectedSource = ref(null)
const fileInput = ref(null)
const attachedFiles = ref([])
const uploadingFile = ref(false)

// Computed
const isLoading = computed(() => chatStore.loading || chatStore.sending)
const hasMessages = computed(() => chatStore.messages.length > 0)

// Get top 5 sources for display (sorted by similarity_percentage descending)
const getTopSources = (sources) => {
  if (!sources || sources.length === 0) return []
  
  // Sort by similarity_percentage descending (highest first)
  const sorted = [...sources].sort((a, b) => {
    const scoreA = parseFloat(a.similarity_percentage) || 0
    const scoreB = parseFloat(b.similarity_percentage) || 0
    return scoreB - scoreA
  })
  
  // Return top 5 only
  return sorted.slice(0, 5)
}

// Auto-scroll to bottom when new message arrives
watch(() => chatStore.messages.length, async () => {
  await nextTick()
  scrollToBottom()
})

// Clear error when starting to send a new message
watch(() => chatStore.sending, (isSending) => {
  if (isSending) {
    // Clear error when starting to send (error already cleared in store, but ensure UI updates)
    chatStore.error = null
  }
})

// Methods
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const handleSendMessage = async () => {
  if (!messageInput.value.trim() || chatStore.sending) return
  
  const message = messageInput.value.trim()
  messageInput.value = ''
  
  // Create conversation if none exists
  if (!chatStore.currentConversation) {
    const result = await chatStore.createConversation('New Chat')
    if (!result.success) {
      alert(`Failed to create conversation: ${chatStore.error || 'Unknown error'}`)
      return
    }
  }
  
  // Send message and handle response
  const result = await chatStore.sendMessage(chatStore.currentConversation.id, message)
  
  if (!result.success) {
    // Show error to user
    const errorMsg = result.error || chatStore.error || 'Failed to send message'
    alert(`Error: ${errorMsg}`)
    console.error('Send message failed:', errorMsg)
  }
}

const handleKeyPress = (event) => {
  // Send on Enter (without Shift)
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSendMessage()
  }
}

// File upload methods
const handleFileClick = () => {
  if (!chatStore.currentConversation) {
    alert('Please create a conversation first')
    return
  }
  fileInput.value.click()
}

const handleFileSelect = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  
  // Validate file type
  const allowedTypes = ['.pdf', '.docx', '.doc', '.txt', '.md']
  const fileExt = '.' + file.name.split('.').pop().toLowerCase()
  if (!allowedTypes.includes(fileExt)) {
    alert(`File type ${fileExt} not allowed. Allowed: ${allowedTypes.join(', ')}`)
    return
  }
  
  // Validate file size (10MB)
  if (file.size > 10 * 1024 * 1024) {
    alert('File size must be less than 10MB')
    return
  }
  
  uploadingFile.value = true
  
  try {
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await axios.post(
      `http://localhost:5000/api/v1/chat/conversations/${chatStore.currentConversation.id}/upload-file`,
      formData,
      {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      }
    )
    
    if (response.data.success) {
      attachedFiles.value.push(response.data.data)
      alert(`✓ File uploaded: ${file.name}`)
    }
  } catch (error) {
    console.error('File upload error:', error)
    alert('Failed to upload file: ' + (error.response?.data?.detail || error.message))
  } finally {
    uploadingFile.value = false
    event.target.value = '' // Reset input
  }
}

const removeFile = async (fileId) => {
  if (!confirm('Remove this file from conversation?')) return
  
  try {
    await axios.delete(
      `http://localhost:5000/api/v1/chat/conversations/${chatStore.currentConversation.id}/files/${fileId}`,
      {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      }
    )
    
    attachedFiles.value = attachedFiles.value.filter(f => f.file_id !== fileId)
  } catch (error) {
    console.error('File remove error:', error)
    alert('Failed to remove file')
  }
}

// Helper methods for accuracy display
const getConfidenceClass = (percentage) => {
  if (percentage >= 80) return 'high'
  if (percentage >= 60) return 'medium'
  return 'low'
}

const getConfidenceText = (level) => {
  const texts = {
    high: '✓ Akurasi Tinggi',
    medium: '○ Akurasi Sedang',
    low: '⚠ Akurasi Rendah',
    unknown: '? Tidak Diketahui'
  }
  return texts[level] || texts.unknown
}

const getRelevanceClass = (percentage) => {
  // Validate percentage: clamp to valid range [0, 100]
  let validPercentage = percentage
  if (typeof percentage !== 'number' || isNaN(percentage)) {
    console.warn(`Invalid percentage value: ${percentage}, using 0`)
    validPercentage = 0
  } else {
    // Clamp to [0, 100] range
    validPercentage = Math.max(0, Math.min(100, percentage))
    if (validPercentage !== percentage) {
      console.warn(`Percentage clamped: ${percentage} -> ${validPercentage}`)
    }
  }
  
  // Classify based on valid percentage
  if (validPercentage >= 85) return 'very-high'
  if (validPercentage >= 70) return 'high'
  if (validPercentage >= 50) return 'medium'
  if (validPercentage >= 20) return 'low'
  return 'very-low'
}

const formatPercentage = (percentage) => {
  // Validate and format percentage for display
  if (typeof percentage !== 'number' || isNaN(percentage)) {
    return '0%'
  }
  
  // Clamp to valid range
  const clamped = Math.max(0, Math.min(100, percentage))
  
  // Format with 2 decimal places if < 1 or > 99, otherwise integer
  if (clamped < 1 || clamped > 99) {
    return clamped.toFixed(2) + '%'
  }
  return Math.round(clamped) + '%'
}

const getRelevanceText = (level) => {
  const texts = {
    very_high: 'Sangat Relevan',
    high: 'Relevan',
    medium: 'Cukup Relevan',
    low: 'Kurang Relevan',
    very_low: 'Sangat Kurang Relevan',
    invalid: 'Score Tidak Valid'
  }
  return texts[level] || level
}

const formatDate = (dateString) => {
  if (!dateString) return 'N/A'
  const date = new Date(dateString)
  return date.toLocaleDateString('id-ID', { 
    year: 'numeric', 
    month: 'long', 
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const viewSource = (source) => {
  selectedSource.value = source
}

const closeSourceModal = () => {
  selectedSource.value = null
}

const formatTime = (timestamp) => {
  const date = new Date(timestamp)
  return date.toLocaleTimeString('id-ID', { 
    hour: '2-digit', 
    minute: '2-digit' 
  })
}

const copyToClipboard = (text) => {
  navigator.clipboard.writeText(text)
}

// Render markdown to HTML
const renderMarkdown = (text) => {
  if (!text) return ''
  return marked.parse(text)
}

// Watch for route parameter changes (when switching between conversations)
watch(() => route.params.id, async (newId, oldId) => {
  if (newId && newId !== oldId) {
    await chatStore.setActiveConversation(newId)
    
    // Load attached files from conversation
    if (chatStore.currentConversation?.attached_files) {
      attachedFiles.value = chatStore.currentConversation.attached_files
    } else {
      attachedFiles.value = []
    }
    
    await nextTick()
    scrollToBottom()
  }
})

// Initialize
onMounted(async () => {
  // Load conversation if ID in route
  const conversationId = route.params.id
  if (conversationId) {
    await chatStore.setActiveConversation(conversationId)
    
    // Load attached files
    if (chatStore.currentConversation?.attached_files) {
      attachedFiles.value = chatStore.currentConversation.attached_files
    }
  }
  
  scrollToBottom()
})
</script>

<template>
  <div class="chat-container">
    <!-- Chat Header -->
    <div class="chat-header">
      <div class="header-left">
        <button class="back-btn" @click="router.push('/chat')">
          ← Back
        </button>
        <h2>{{ chatStore.currentConversation?.title || 'Asisten SPBE' }}</h2>
      </div>
      <div class="header-right">
        <button 
          class="toggle-sources-btn" 
          @click="showSources = !showSources"
          :class="{ active: showSources }"
        >
          {{ showSources ? '📚 Hide Sources' : '📚 Show Sources' }}
        </button>
      </div>
    </div>

    <!-- Chat Content -->
    <div class="chat-content">
      <!-- Messages Area -->
      <div class="messages-container" ref="messagesContainer">
        <!-- Welcome Message -->
        <div v-if="!hasMessages" class="welcome-message">
          <div class="welcome-icon">💬</div>
          <h3>Selamat datang di Asisten Regulasi SPBE!</h3>
          <p>Tanyakan tentang peraturan SPBE, arsitektur sistem pemerintahan, keamanan informasi, tata kelola TIK, dan regulasi pemerintahan digital di Indonesia.</p>
          <div class="example-questions">
            <p><strong>Contoh pertanyaan:</strong></p>
            <ul>
              <li>Apa yang dimaksud dengan Arsitektur SPBE menurut Perpres 95/2018?</li>
              <li>Bagaimana prinsip interoperabilitas dalam SPBE?</li>
              <li>Apa saja domain SPBE dan bagaimana hubungannya?</li>
              <li>Apa persyaratan keamanan informasi dalam SPBE?</li>
              <li>Bagaimana tata kelola TIK pemerintahan menurut Permenpan RB 59/2020?</li>
            </ul>
          </div>
        </div>

        <!-- Messages -->
        <div 
          v-for="(message, index) in chatStore.messages" 
          :key="index"
          class="message"
          :class="{ 'user-message': message.role === 'user', 'assistant-message': message.role === 'assistant' }"
        >
          <div class="message-content">
            <div class="message-header">
              <span class="message-role">
                {{ message.role === 'user' ? '👤 You' : '🤖 Assistant' }}
              </span>
              <span class="message-time">{{ formatTime(message.timestamp) }}</span>
            </div>
            
            <!-- Render Markdown for assistant, plain text for user -->
            <div 
              v-if="message.role === 'assistant'" 
              class="message-text markdown-content" 
              v-html="renderMarkdown(message.content)"
            ></div>
            <div v-else class="message-text">{{ message.content }}</div>
            
            <!-- Accuracy Indicator (for assistant messages) -->
            <div v-if="message.role === 'assistant' && message.accuracy_percentage !== undefined" class="accuracy-indicator">
              <div class="accuracy-bar-container">
                <div class="accuracy-label">
                  <span class="label-text">Akurasi Sistem:</span>
                  <span class="accuracy-percentage" :class="getConfidenceClass(message.accuracy_percentage)">
                    {{ message.accuracy_percentage }}%
                  </span>
                </div>
                <div class="accuracy-bar">
                  <div 
                    class="accuracy-fill" 
                    :style="{ width: message.accuracy_percentage + '%' }"
                    :class="getConfidenceClass(message.accuracy_percentage)"
                  ></div>
                </div>
                <div class="confidence-badge" :class="message.confidence_level">
                  {{ getConfidenceText(message.confidence_level) }}
                </div>
              </div>
              <div class="sources-summary">
                📚 Berdasarkan {{ message.total_sources }} dokumen pendukung
              </div>
            </div>
            
            <!-- Sources (for assistant messages) -->
            <div v-if="message.role === 'assistant' && message.sources && message.sources.length > 0 && showSources" class="message-sources">
              <div class="sources-header">
                <span class="sources-icon">📎</span>
                <span class="sources-title">
                  Sources 
                  <span v-if="message.sources.length > 5">
                    (5 teratas dari {{ message.sources.length }})
                  </span>
                  <span v-else>
                    ({{ message.sources.length }})
                  </span>
                </span>
              </div>
              <div class="sources-list">
                <div 
                  v-for="(source, idx) in getTopSources(message.sources)" 
                  :key="source.id || idx"
                  class="source-item"
                  @click="viewSource(source)"
                >
                  <div class="source-header">
                    <span class="source-number">#{source.id}</span>
                    <span class="source-filename">{{ source.filename }}</span>
                    <span class="source-score" :class="getRelevanceClass(source.similarity_percentage)">
                      {{ formatPercentage(source.similarity_percentage) }}
                    </span>
                  </div>
                  <div class="source-meta">
                    <span class="relevance-badge" :class="source.relevance_score">
                      {{ getRelevanceText(source.relevance_score) }}
                    </span>
                    <span v-if="source.is_uploaded_file" class="uploaded-file-badge">📎 Uploaded File</span>
                    <span v-if="source.is_legal_document" class="legal-badge">⚖️ Dokumen Legal</span>
                    <span v-if="source.document_type" class="doc-type">{{ source.document_type }} {{ source.document_number }}</span>
                  </div>
                  <!-- Pasal/Ayat Info - More Prominent -->
                  <div v-if="source.pasal || source.ayat" class="legal-info prominent">
                    <span class="pasal-ayat-label">📜 Referensi:</span>
                    <span v-if="source.pasal" class="pasal-text">{{ source.pasal }}</span>
                    <span v-if="source.ayat" class="ayat-text">Ayat {{ source.ayat }}</span>
                  </div>
                  <div class="source-preview">
                    {{ source.text_preview || (source.content && source.content.substring(0, 150)) }}...
                  </div>
                </div>
              </div>
            </div>
            
            <!-- Metadata (for assistant messages) -->
            <div v-if="message.role === 'assistant' && message.metadata" class="message-metadata">
              <span class="metadata-item">
                🤖 {{ message.metadata.model }}
              </span>
              <span class="metadata-item" v-if="message.metadata.usage">
                📊 {{ message.metadata.usage.total_tokens }} tokens
              </span>
            </div>
          </div>
        </div>

        <!-- Loading Indicator -->
        <div v-if="chatStore.sending" class="message assistant-message loading">
          <div class="message-content">
            <div class="message-header">
              <span class="message-role">🤖 Assistant</span>
            </div>
            <div class="loading-content">
              <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
              <p class="loading-text">Processing your question... This may take a moment.</p>
            </div>
          </div>
        </div>
        
        <!-- Error Message -->
        <div v-if="chatStore.error && !chatStore.sending" class="message assistant-message error-message">
          <div class="message-content">
            <div class="message-header">
              <span class="message-role">⚠️ Error</span>
            </div>
            <div class="error-content">
              <p>{{ chatStore.error }}</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Attached Files Section (ChatGPT-style) -->
      <div v-if="attachedFiles.length > 0" class="attached-files-section">
        <div class="files-header">📎 Attached Files</div>
        <div class="files-list">
          <div v-for="file in attachedFiles" :key="file.file_id" class="file-chip">
            <span class="file-icon">📄</span>
            <span class="file-name">{{ file.filename }}</span>
            <span class="file-info">({{ file.chunks_count }} chunks)</span>
            <button class="remove-file-btn" @click="removeFile(file.file_id)" title="Remove file">✕</button>
          </div>
        </div>
      </div>

      <!-- Input Area -->
      <div class="input-container">
        <div class="input-wrapper">
          <!-- Hidden file input -->
          <input
            ref="fileInput"
            type="file"
            @change="handleFileSelect"
            accept=".pdf,.docx,.doc,.txt,.md"
            style="display: none"
          />
          
          <!-- File upload button -->
          <button 
            class="attach-btn"
            @click="handleFileClick"
            :disabled="isLoading || uploadingFile"
            title="Attach file (PDF, DOCX, TXT, MD)"
          >
            <span v-if="!uploadingFile">📎</span>
            <span v-else class="spinner-small"></span>
          </button>
          
          <textarea
            v-model="messageInput"
            @keypress="handleKeyPress"
            placeholder="Type your message here... (Press Enter to send, Shift+Enter for new line)"
            :disabled="isLoading"
            rows="3"
          ></textarea>
          <button 
            class="send-btn"
            @click="handleSendMessage"
            :disabled="!messageInput.trim() || isLoading"
          >
            <span v-if="!chatStore.sending">Send →</span>
            <span v-else>Sending...</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Source Detail Modal -->
    <div v-if="selectedSource" class="modal-overlay" @click="closeSourceModal">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>Source Detail</h3>
          <button class="close-btn" @click="closeSourceModal">✕</button>
        </div>
        <div class="modal-body">
          <div class="source-detail-info">
            <div class="info-row">
              <strong>Filename:</strong> {{ selectedSource.filename }}
            </div>
            <div class="info-row">
              <strong>Document ID:</strong> {{ selectedSource.document_id }}
            </div>
            <div class="info-row">
              <strong>Chunk:</strong> {{ selectedSource.chunk_index }}
            </div>
            <div class="info-row">
              <strong>Similarity Score:</strong> 
              <span class="score-badge" :class="getRelevanceClass(selectedSource.similarity_percentage)">
                {{ selectedSource.similarity_percentage }}%
              </span>
            </div>
            <div class="info-row">
              <strong>Relevance Level:</strong> 
              <span class="relevance-badge" :class="selectedSource.relevance_score">
                {{ getRelevanceText(selectedSource.relevance_score) }}
              </span>
            </div>
            <div v-if="selectedSource.is_legal_document" class="info-row">
              <strong>Document Type:</strong> 
              <span class="legal-badge">{{ selectedSource.document_type }} {{ selectedSource.document_number }}</span>
            </div>
            <!-- Pasal/Ayat - More Prominent -->
            <div v-if="selectedSource.pasal || selectedSource.ayat" class="info-row pasal-ayat-row">
              <strong>📜 Referensi Pasal/Ayat:</strong> 
              <div class="pasal-ayat-content">
                <span v-if="selectedSource.pasal" class="pasal-badge">{{ selectedSource.pasal }}</span>
                <span v-if="selectedSource.ayat" class="ayat-badge">Ayat {{ selectedSource.ayat }}</span>
              </div>
            </div>
            <div v-if="selectedSource.uploaded_at" class="info-row">
              <strong>Uploaded:</strong> {{ formatDate(selectedSource.uploaded_at) }}
            </div>
          </div>
          <div class="source-content">
            <div class="content-header">
              <strong>Content:</strong>
              <button 
                class="copy-btn"
                @click="copyToClipboard(selectedSource.content)"
                title="Copy to clipboard"
              >
                📋 Copy
              </button>
            </div>
            <pre>{{ selectedSource.content }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px); /* Adjust based on navbar height */
  background-color: #f5f7fa;
}

/* Header */
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  background: white;
  border-bottom: 1px solid #e5e7eb;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  padding: 8px 16px;
  background: transparent;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.back-btn:hover {
  background: #f9fafb;
}

.chat-header h2 {
  font-size: 20px;
  color: #1f2937;
  margin: 0;
}

.toggle-sources-btn {
  padding: 8px 16px;
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.toggle-sources-btn:hover,
.toggle-sources-btn.active {
  background: #3b82f6;
  color: white;
  border-color: #3b82f6;
}

/* Chat Content */
.chat-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Welcome Message */
.welcome-message {
  max-width: 600px;
  margin: 40px auto;
  text-align: center;
  padding: 32px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.welcome-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.welcome-message h3 {
  font-size: 24px;
  color: #1f2937;
  margin-bottom: 12px;
}

.welcome-message p {
  color: #6b7280;
  font-size: 16px;
  line-height: 1.5;
  margin-bottom: 24px;
}

.example-questions {
  text-align: left;
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
}

.example-questions p {
  margin-bottom: 12px;
  color: #374151;
  font-weight: 600;
}

.example-questions ul {
  margin: 0;
  padding-left: 20px;
}

.example-questions li {
  color: #6b7280;
  margin-bottom: 8px;
  font-size: 14px;
}

/* Messages */
.message {
  display: flex;
  margin-bottom: 16px;
}

.user-message {
  justify-content: flex-end;
}

.user-message .message-content {
  background: #3b82f6;
  color: white;
  border-radius: 16px 16px 4px 16px;
  max-width: 70%;
}

.assistant-message .message-content {
  background: white;
  color: #1f2937;
  border-radius: 16px 16px 16px 4px;
  max-width: 85%;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  padding: 20px 24px;
}

.message-content {
  padding: 16px 20px;
}

.message-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
}

.user-message .message-header {
  color: rgba(255, 255, 255, 0.9);
}

.assistant-message .message-header {
  color: #6b7280;
}

.message-role {
  font-weight: 600;
}

.message-time {
  opacity: 0.7;
}

.message-text {
  font-size: 15px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-wrap: break-word;
}

/* Markdown Content Styling - Enhanced for readability */
.markdown-content {
  white-space: normal;
  font-size: 15px;
  line-height: 1.8;
  color: #1f2937;
}

.markdown-content > *:first-child {
  margin-top: 0 !important;
}

.markdown-content > *:last-child {
  margin-bottom: 0 !important;
}

/* Headings with better hierarchy */
.markdown-content h1,
.markdown-content h2,
.markdown-content h3,
.markdown-content h4 {
  margin-top: 1.75em;
  margin-bottom: 0.85em;
  font-weight: 700;
  line-height: 1.4;
  color: #111827;
  letter-spacing: -0.01em;
}

.markdown-content h1 {
  font-size: 1.85em;
  border-bottom: 3px solid #3b82f6;
  padding-bottom: 0.4em;
  margin-top: 0;
}

.markdown-content h2 {
  font-size: 1.6em;
  border-bottom: 2px solid #e5e7eb;
  padding-bottom: 0.35em;
}

.markdown-content h3 {
  font-size: 1.35em;
  color: #374151;
  border-left: 4px solid #3b82f6;
  padding-left: 0.75em;
}

.markdown-content h4 {
  font-size: 1.15em;
  color: #4b5563;
}

/* Paragraphs with optimal spacing */
.markdown-content p {
  margin-bottom: 1.25em;
  line-height: 1.85;
  text-align: justify;
}

/* Strong emphasis - more visible */
.markdown-content strong {
  font-weight: 700;
  color: #0f172a;
  background: linear-gradient(180deg, transparent 65%, #fef08a 65%);
  padding: 0 2px;
}

.markdown-content em {
  font-style: italic;
  color: #374151;
}

/* Lists with better spacing and bullets */
.markdown-content ul,
.markdown-content ol {
  margin-left: 0;
  margin-bottom: 1.5em;
  padding-left: 2em;
}

.markdown-content ul {
  list-style-type: disc;
}

.markdown-content ol {
  list-style-type: decimal;
}

.markdown-content li {
  margin-bottom: 0.75em;
  line-height: 1.8;
  padding-left: 0.5em;
}

.markdown-content li p {
  margin-bottom: 0.5em;
}

.markdown-content li > ul,
.markdown-content li > ol {
  margin-top: 0.5em;
  margin-bottom: 0.5em;
}

/* Nested lists */
.markdown-content ul ul {
  list-style-type: circle;
}

.markdown-content ul ul ul {
  list-style-type: square;
}

/* Horizontal rule - more prominent */
.markdown-content hr {
  border: none;
  border-top: 2px solid #d1d5db;
  margin: 2em 0;
  opacity: 0.8;
}

/* Inline code - highlighted */
.markdown-content code {
  background: #fef3c7;
  color: #92400e;
  padding: 0.2em 0.5em;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9em;
  border: 1px solid #fde68a;
}

/* Code blocks - dark theme */
.markdown-content pre {
  background: #1e293b;
  color: #e2e8f0;
  padding: 1.25em;
  border-radius: 8px;
  overflow-x: auto;
  margin-bottom: 1.5em;
  border-left: 4px solid #3b82f6;
}

.markdown-content pre code {
  background: transparent;
  color: inherit;
  padding: 0;
  border: none;
  font-size: 0.9em;
  line-height: 1.6;
}

/* Blockquote - styled callout */
.markdown-content blockquote {
  border-left: 4px solid #3b82f6;
  background: #eff6ff;
  padding: 1em 1.25em;
  margin: 1.5em 0;
  color: #1e40af;
  border-radius: 0 6px 6px 0;
  font-style: normal;
}

.markdown-content blockquote p {
  margin-bottom: 0.5em;
}

/* Links - clear and clickable */
.markdown-content a {
  color: #2563eb;
  text-decoration: underline;
  text-decoration-color: rgba(37, 99, 235, 0.3);
  text-underline-offset: 2px;
  transition: all 0.2s;
  font-weight: 500;
}

.markdown-content a:hover {
  color: #1d4ed8;
  text-decoration-color: #1d4ed8;
}

/* Tables - clean design */
.markdown-content table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 1.5em;
  border-radius: 8px;
  overflow: hidden;
}

.markdown-content th,
.markdown-content td {
  border: 1px solid #e5e7eb;
  padding: 0.75em 1em;
  text-align: left;
}

.markdown-content th {
  background: #f3f4f6;
  font-weight: 700;
  color: #374151;
}

.markdown-content tr:nth-child(even) {
  background: #f9fafb;
}

.markdown-content tr:hover {
  background: #f3f4f6;
}

/* Better spacing for numbered content */
.markdown-content ol > li::marker {
  font-weight: 700;
  color: #3b82f6;
}

/* Separation between sections */
.markdown-content h2 + p,
.markdown-content h3 + p,
.markdown-content h4 + p {
  margin-top: 0.5em;
}

/* Sources */
.message-sources {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #e5e7eb;
}

.sources-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 600;
  color: #374151;
}

.sources-icon {
  font-size: 16px;
}

.sources-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* Accuracy Indicator */
.accuracy-indicator {
  margin-top: 16px;
  padding: 16px;
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border-left: 4px solid #3b82f6;
  border-radius: 8px;
}

.accuracy-bar-container {
  margin-bottom: 8px;
}

.accuracy-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.label-text {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
}

.accuracy-percentage {
  font-size: 18px;
  font-weight: 700;
}

.accuracy-percentage.high {
  color: #059669;
}

.accuracy-percentage.medium {
  color: #d97706;
}

.accuracy-percentage.low {
  color: #dc2626;
}

.accuracy-bar {
  height: 8px;
  background: #e5e7eb;
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 8px;
}

.accuracy-fill {
  height: 100%;
  transition: width 0.5s ease;
  border-radius: 4px;
}

.accuracy-fill.high {
  background: linear-gradient(90deg, #10b981 0%, #059669 100%);
}

.accuracy-fill.medium {
  background: linear-gradient(90deg, #f59e0b 0%, #d97706 100%);
}

.accuracy-fill.low {
  background: linear-gradient(90deg, #ef4444 0%, #dc2626 100%);
}

.confidence-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.confidence-badge.high {
  background: #d1fae5;
  color: #065f46;
}

.confidence-badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.confidence-badge.low {
  background: #fecaca;
  color: #991b1b;
}

.sources-summary {
  margin-top: 8px;
  font-size: 12px;
  color: #6b7280;
  font-style: italic;
}

.source-item {
  padding: 12px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.source-item:hover {
  background: #f3f4f6;
  border-color: #3b82f6;
  transform: translateY(-2px);
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.source-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  gap: 8px;
}

.source-number {
  font-size: 11px;
  font-weight: 700;
  color: #6b7280;
  background: #e5e7eb;
  padding: 2px 6px;
  border-radius: 4px;
  min-width: 24px;
  text-align: center;
}

.source-filename {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: #1f2937;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.source-score {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
}

.source-score.very-high {
  background: #d1fae5;
  color: #065f46;
}

.source-score.high {
  background: #dbeafe;
  color: #1e40af;
}

.source-score.medium {
  background: #fed7aa;
  color: #92400e;
}

.source-score.low {
  background: #fecaca;
  color: #991b1b;
}

.source-meta {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.relevance-badge {
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}

.relevance-badge.very_high {
  background: #d1fae5;
  color: #065f46;
}

.relevance-badge.high {
  background: #dbeafe;
  color: #1e40af;
}

.relevance-badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.relevance-badge.low {
  background: #fecaca;
  color: #991b1b;
}

.legal-badge,
.doc-type,
.uploaded-file-badge {
  font-size: 10px;
  padding: 2px 8px;
  background: #f3e8ff;
  color: #6b21a8;
  border-radius: 10px;
  font-weight: 600;
}

.uploaded-file-badge {
  background: #dbeafe;
  color: #1e40af;
}

.source-preview {
  font-size: 12px;
  color: #6b7280;
  line-height: 1.4;
  margin-bottom: 6px;
}

.legal-info {
  display: flex;
  gap: 8px;
  font-size: 11px;
  color: #4b5563;
  font-weight: 500;
}

.legal-info span {
  background: #f3f4f6;
  padding: 2px 8px;
  border-radius: 4px;
}

/* Prominent Pasal/Ayat styling */
.legal-info.prominent {
  background: #f0f9ff;
  border-left: 3px solid #0ea5e9;
  padding: 8px 12px;
  margin: 8px 0;
  border-radius: 4px;
  font-size: 13px;
  align-items: center;
}

.legal-info.prominent .pasal-ayat-label {
  font-weight: 600;
  color: #0369a1;
  margin-right: 8px;
}

.legal-info.prominent .pasal-text {
  font-weight: 600;
  color: #0c4a6e;
  background: #e0f2fe;
  padding: 2px 8px;
  border-radius: 3px;
  margin-right: 6px;
}

.legal-info.prominent .ayat-text {
  font-weight: 600;
  color: #0c4a6e;
  background: #e0f2fe;
  padding: 2px 8px;
  border-radius: 3px;
}

/* Pasal/Ayat in Source Detail Modal */
.pasal-ayat-row {
  background: #f0f9ff;
  border-left: 4px solid #0ea5e9;
  padding: 12px;
  border-radius: 6px;
  margin: 8px 0;
}

.pasal-ayat-row strong {
  color: #0369a1;
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
}

.pasal-ayat-content {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 4px;
}

.pasal-badge, .ayat-badge {
  background: #0ea5e9;
  color: white;
  padding: 4px 12px;
  border-radius: 4px;
  font-weight: 600;
  font-size: 13px;
  display: inline-block;
}

.ayat-badge {
  background: #0284c7;
}

/* Metadata */
.message-metadata {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.metadata-item {
  font-size: 11px;
  color: #6b7280;
  display: flex;
  align-items: center;
  gap: 4px;
}

/* Typing Indicator */
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 8px 0;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #9ca3af;
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
  }
  30% {
    transform: translateY(-10px);
  }
}

/* Personal Docs Section */
.personal-docs-section {
  padding: 12px 24px;
  background: #fef3c7;
  border-top: 1px solid #fbbf24;
}

/* Input Area */
.input-container {
  padding: 16px 24px;
  background: white;
  border-top: 1px solid #e5e7eb;
}

.input-wrapper {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-wrapper textarea {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  font-size: 15px;
  font-family: inherit;
  resize: none;
  transition: border-color 0.2s;
}

.input-wrapper textarea:focus {
  outline: none;
  border-color: #3b82f6;
}

.input-wrapper textarea:disabled {
  background: #f9fafb;
  cursor: not-allowed;
}

.send-btn {
  padding: 12px 24px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.send-btn:hover:not(:disabled) {
  background: #2563eb;
}

.send-btn:disabled {
  background: #9ca3af;
  cursor: not-allowed;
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
  padding: 24px;
}

.modal-content {
  background: white;
  border-radius: 16px;
  max-width: 800px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid #e5e7eb;
}

.modal-header h3 {
  margin: 0;
  font-size: 20px;
  color: #1f2937;
}

.close-btn {
  background: transparent;
  border: none;
  font-size: 24px;
  color: #6b7280;
  cursor: pointer;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  transition: all 0.2s;
}

.close-btn:hover {
  background: #f3f4f6;
  color: #1f2937;
}

.modal-body {
  padding: 24px;
  overflow-y: auto;
}

.source-detail-info {
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.info-row {
  padding: 8px 0;
  display: flex;
  gap: 8px;
  border-bottom: 1px solid #e5e7eb;
}

.info-row:last-child {
  border-bottom: none;
}

.info-row strong {
  color: #374151;
  min-width: 140px;
}

.score-badge {
  padding: 2px 8px;
  background: #dbeafe;
  color: #1e40af;
  border-radius: 4px;
  font-weight: 600;
  font-size: 13px;
}

.source-content {
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.copy-btn {
  padding: 6px 12px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.copy-btn:hover {
  background: #2563eb;
}

.source-content pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 14px;
  line-height: 1.6;
  color: #1f2937;
}

/* Responsive */
@media (max-width: 768px) {
  .chat-header {
    padding: 12px 16px;
  }
  
  .chat-header h2 {
    font-size: 16px;
  }
  
  .back-btn {
    padding: 6px 12px;
    font-size: 14px;
  }
  
  .toggle-sources-btn {
    padding: 6px 12px;
    font-size: 14px;
  }
  
  .messages-container {
    padding: 16px;
  }
  
  .user-message .message-content,
  .assistant-message .message-content {
    max-width: 90%;
  }
  
  .input-container {
    padding: 12px 16px;
  }
  
  .input-wrapper {
    flex-direction: column;
    align-items: stretch;
  }
  
  .send-btn {
    width: 100%;
  }
  
  .modal-overlay {
    padding: 16px;
  }
  
  .modal-content {
    max-height: 85vh;
  }
}

/* Attached Files Section */
.attached-files-section {
  padding: 12px 20px;
  background: #f0f9ff;
  border-bottom: 1px solid #bae6fd;
}

.files-header {
  font-size: 13px;
  color: #0369a1;
  font-weight: 600;
  margin-bottom: 8px;
}

.files-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.file-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: white;
  border: 1px solid #7dd3fc;
  border-radius: 20px;
  font-size: 13px;
  color: #0c4a6e;
}

.file-icon {
  font-size: 14px;
}

.file-name {
  font-weight: 500;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-info {
  color: #64748b;
  font-size: 12px;
}

.remove-file-btn {
  background: none;
  border: none;
  color: #94a3b8;
  cursor: pointer;
  padding: 2px 4px;
  font-size: 16px;
  line-height: 1;
  transition: color 0.2s;
}

.remove-file-btn:hover {
  color: #ef4444;
}

/* Attach Button */
.attach-btn {
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 10px 14px;
  cursor: pointer;
  font-size: 18px;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
}

.attach-btn:hover:not(:disabled) {
  background: #e2e8f0;
  border-color: #94a3b8;
}

.attach-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.spinner-small {
  display: inline-block;
  width: 16px;
  height: 16px;
  border: 2px solid #cbd5e1;
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Update input wrapper to accommodate attach button */
.input-wrapper {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.input-wrapper textarea {
  flex: 1;
}
</style>
