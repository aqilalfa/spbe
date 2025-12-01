<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'

const router = useRouter()
const chatStore = useChatStore()

const searchQuery = ref('')
const showDeleteConfirm = ref(false)
const conversationToDelete = ref(null)

// Computed
const filteredConversations = computed(() => {
  if (!searchQuery.value.trim()) {
    return chatStore.conversations
  }
  
  const query = searchQuery.value.toLowerCase()
  return chatStore.conversations.filter(conv => 
    conv.title.toLowerCase().includes(query)
  )
})

// Methods
const startNewChat = async () => {
  const result = await chatStore.createConversation('New Chat')
  if (result.success) {
    router.push(`/chat/${result.data.id}`)
  }
}

const openConversation = async (conversationId) => {
  router.push(`/chat/${conversationId}`)
}

const confirmDelete = (conversation, event) => {
  event.stopPropagation()
  conversationToDelete.value = conversation
  showDeleteConfirm.value = true
}

const deleteConversation = async () => {
  if (!conversationToDelete.value) return
  
  const result = await chatStore.deleteConversation(conversationToDelete.value.id)
  if (result.success) {
    // If deleted conversation was active, redirect to chat home
    if (chatStore.currentConversation?.id === conversationToDelete.value.id) {
      router.push('/chat')
    }
  }
  
  showDeleteConfirm.value = false
  conversationToDelete.value = null
}

const cancelDelete = () => {
  showDeleteConfirm.value = false
  conversationToDelete.value = null
}

const formatDate = (dateString) => {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now - date
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMs / 3600000)
  const diffDays = Math.floor(diffMs / 86400000)
  
  if (diffMins < 1) return 'Just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  if (diffDays < 7) return `${diffDays}d ago`
  
  return date.toLocaleDateString('id-ID', { 
    month: 'short', 
    day: 'numeric' 
  })
}

// Initialize
onMounted(async () => {
  await chatStore.listConversations()
})
</script>

<template>
  <div class="chat-history">
    <!-- Header -->
    <div class="history-header">
      <h3>💬 Chat History</h3>
      <button class="new-chat-btn" @click="startNewChat" :disabled="chatStore.loading">
        <span class="btn-icon">+</span>
        New Chat
      </button>
    </div>

    <!-- Search -->
    <div class="search-container">
      <input 
        v-model="searchQuery"
        type="text" 
        placeholder="Search conversations..."
        class="search-input"
      />
      <span class="search-icon">🔍</span>
    </div>

    <!-- Conversations List -->
    <div class="conversations-list">
      <!-- Loading State -->
      <div v-if="chatStore.loading && chatStore.conversations.length === 0" class="loading-state">
        <div class="spinner"></div>
        <p>Loading conversations...</p>
      </div>

      <!-- Empty State -->
      <div v-else-if="filteredConversations.length === 0" class="empty-state">
        <div class="empty-icon">💭</div>
        <p v-if="searchQuery">No conversations found</p>
        <p v-else>No conversations yet</p>
        <p class="empty-hint">Start a new chat to begin!</p>
      </div>

      <!-- Conversations -->
      <div 
        v-for="conversation in filteredConversations" 
        :key="conversation.id"
        class="conversation-item"
        :class="{ active: chatStore.currentConversation?.id === conversation.id }"
        @click="openConversation(conversation.id)"
      >
        <div class="conversation-content">
          <div class="conversation-header">
            <h4 class="conversation-title">{{ conversation.title }}</h4>
            <button 
              class="delete-btn"
              @click="confirmDelete(conversation, $event)"
              title="Delete conversation"
            >
              🗑️
            </button>
          </div>
          
          <div class="conversation-meta">
            <span class="message-count">
              💬 {{ conversation.message_count }} message{{ conversation.message_count !== 1 ? 's' : '' }}
            </span>
            <span class="conversation-date">
              {{ formatDate(conversation.updated_at) }}
            </span>
          </div>
          
          <div v-if="conversation.tags && conversation.tags.length > 0" class="conversation-tags">
            <span v-for="tag in conversation.tags.slice(0, 3)" :key="tag" class="tag">
              {{ tag }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Delete Confirmation Modal -->
    <div v-if="showDeleteConfirm" class="modal-overlay" @click="cancelDelete">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>⚠️ Delete Conversation</h3>
        </div>
        <div class="modal-body">
          <p>Are you sure you want to delete this conversation?</p>
          <p class="modal-warning">
            <strong>{{ conversationToDelete?.title }}</strong>
          </p>
          <p class="modal-hint">This action cannot be undone.</p>
        </div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="cancelDelete">Cancel</button>
          <button class="btn-delete" @click="deleteConversation">Delete</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-history {
  width: 320px;
  height: 100%;
  background: white;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Header */
.history-header {
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.history-header h3 {
  margin: 0 0 16px 0;
  font-size: 18px;
  color: #1f2937;
}

.new-chat-btn {
  width: 100%;
  padding: 12px;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.2s;
}

.new-chat-btn:hover:not(:disabled) {
  background: #2563eb;
}

.new-chat-btn:disabled {
  background: #9ca3af;
  cursor: not-allowed;
}

.btn-icon {
  font-size: 20px;
  font-weight: bold;
}

/* Search */
.search-container {
  padding: 16px 20px;
  border-bottom: 1px solid #e5e7eb;
  position: relative;
}

.search-input {
  width: 100%;
  padding: 10px 36px 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 14px;
  transition: border-color 0.2s;
}

.search-input:focus {
  outline: none;
  border-color: #3b82f6;
}

.search-icon {
  position: absolute;
  right: 32px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 16px;
  pointer-events: none;
}

/* Conversations List */
.conversations-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

/* Loading State */
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  color: #6b7280;
}

.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #e5e7eb;
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 12px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Empty State */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
  color: #6b7280;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 12px;
  opacity: 0.5;
}

.empty-state p {
  margin: 4px 0;
  font-size: 14px;
}

.empty-hint {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 8px;
}

/* Conversation Item */
.conversation-item {
  padding: 12px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.conversation-item:hover {
  background: #f9fafb;
  border-color: #e5e7eb;
}

.conversation-item.active {
  background: #eff6ff;
  border-color: #3b82f6;
}

.conversation-content {
  width: 100%;
}

.conversation-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
  gap: 8px;
}

.conversation-title {
  flex: 1;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #1f2937;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.delete-btn {
  background: transparent;
  border: none;
  padding: 4px;
  cursor: pointer;
  font-size: 14px;
  opacity: 0;
  transition: opacity 0.2s;
}

.conversation-item:hover .delete-btn {
  opacity: 1;
}

.delete-btn:hover {
  transform: scale(1.1);
}

.conversation-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 8px;
}

.message-count {
  display: flex;
  align-items: center;
  gap: 4px;
}

.conversation-date {
  font-size: 11px;
  color: #9ca3af;
}

.conversation-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}

.tag {
  padding: 2px 8px;
  background: #f3f4f6;
  border-radius: 4px;
  font-size: 11px;
  color: #6b7280;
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
  border-radius: 12px;
  max-width: 400px;
  width: 100%;
  overflow: hidden;
}

.modal-header {
  padding: 20px;
  border-bottom: 1px solid #e5e7eb;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  color: #1f2937;
}

.modal-body {
  padding: 20px;
}

.modal-body p {
  margin: 0 0 12px 0;
  color: #6b7280;
  font-size: 14px;
  line-height: 1.5;
}

.modal-warning {
  color: #1f2937;
  font-size: 15px;
}

.modal-hint {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 8px;
}

.modal-footer {
  padding: 16px 20px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.btn-cancel,
.btn-delete {
  padding: 10px 20px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-cancel {
  background: #f3f4f6;
  color: #374151;
}

.btn-cancel:hover {
  background: #e5e7eb;
}

.btn-delete {
  background: #ef4444;
  color: white;
}

.btn-delete:hover {
  background: #dc2626;
}

/* Scrollbar */
.conversations-list::-webkit-scrollbar {
  width: 6px;
}

.conversations-list::-webkit-scrollbar-track {
  background: transparent;
}

.conversations-list::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.conversations-list::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}

/* Responsive */
@media (max-width: 1024px) {
  .chat-history {
    width: 280px;
  }
}

@media (max-width: 768px) {
  .chat-history {
    position: fixed;
    left: -100%;
    top: 0;
    width: 80%;
    max-width: 320px;
    z-index: 100;
    transition: left 0.3s;
    box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  }
  
  .chat-history.show {
    left: 0;
  }
}
</style>
