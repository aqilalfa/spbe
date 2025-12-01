<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import axios from 'axios'

const router = useRouter()
const authStore = useAuthStore()

const stats = ref({
  total_conversations: 0,
  total_documents: 0,
  active_model: 'Loading...'
})

const systemStatus = ref({
  rag_ready: false,
  vector_db_ready: false,
  checking: true
})

const recentConversations = ref([])
const loading = ref(true)
const error = ref(null)
const isFirstTime = ref(false)

import { API_ENDPOINTS } from '../config/api'

const getHeaders = () => ({
  'Authorization': `Bearer ${authStore.token}`,
  'Content-Type': 'application/json'
})

const fetchUserStats = async () => {
  try {
    loading.value = true
    error.value = null
    
    console.log('Fetching user stats...')
    console.log('Token:', authStore.token ? 'Present' : 'Missing')
    
    const response = await axios.get(API_ENDPOINTS.users.stats, {
      headers: getHeaders()
    })
    
    console.log('User stats response:', response.data)
    
    if (response.data.success) {
      const data = response.data.data
      stats.value = {
        total_conversations: data.total_conversations || 0,
        total_documents: data.total_documents || 0,
        active_model: data.active_model || 'Unknown'
      }
      
      console.log('Stats updated:', stats.value)
      
      // Check if user is new (no conversations and no documents)
      isFirstTime.value = stats.value.total_conversations === 0 && stats.value.total_documents === 0
      console.log('Is first time user:', isFirstTime.value)
    }
  } catch (err) {
    console.error('Failed to fetch user stats:', err)
    console.error('Error response:', err.response?.data)
    error.value = 'Gagal memuat statistik'
  } finally {
    loading.value = false
  }
}

const fetchRecentConversations = async () => {
  try {
    const response = await axios.get(`${API_ENDPOINTS.users.activity}?limit=6`, {
      headers: getHeaders()
    })
    
    if (response.data.success) {
      recentConversations.value = response.data.data.recent_conversations || []
    }
  } catch (err) {
    console.error('Failed to fetch recent conversations:', err)
  }
}

const checkSystemStatus = async () => {
  try {
    systemStatus.value.checking = true
    // Health endpoint is at /api/health (not /api/v1/health)
    const response = await axios.get(API_ENDPOINTS.system.health, {
      headers: getHeaders()
    })
    
    console.log('Health check response:', response.data)
    
    if (response.data.success) {
      systemStatus.value = {
        rag_ready: response.data.rag_ready === true,
        vector_db_ready: response.data.database === 'connected',
        checking: false
      }
    }
  } catch (err) {
    console.error('Failed to check system status:', err)
    console.error('Error details:', err.response?.data || err.message)
    systemStatus.value = {
      rag_ready: false,
      vector_db_ready: false,
      checking: false
    }
  }
}

const timeAgo = (dateString) => {
  if (!dateString) return 'N/A'
  const date = new Date(dateString)
  const now = new Date()
  const seconds = Math.floor((now - date) / 1000)
  
  if (seconds < 60) return 'Baru saja'
  if (seconds < 3600) return `${Math.floor(seconds / 60)} menit lalu`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} jam lalu`
  if (seconds < 604800) return `${Math.floor(seconds / 86400)} hari lalu`
  const date_formatted = date.toLocaleDateString('id-ID', { 
    day: 'numeric', 
    month: 'short' 
  })
  return date_formatted
}

const username = computed(() => authStore.user?.full_name || authStore.user?.username || 'User')

const navigateToConversation = (conversationId) => {
  router.push(`/chat/${conversationId}`)
}

const startNewChat = () => {
  router.push('/chat')
}

const uploadDocument = () => {
  router.push('/documents/upload')
}

onMounted(async () => {
  await Promise.all([
    fetchUserStats(),
    fetchRecentConversations(),
    checkSystemStatus()
  ])
})
</script>

<template>
  <div class="dashboard">
    <div class="dashboard-container">
      <!-- Header dengan Model Status Badge -->
      <div class="header">
        <div class="header-content">
          <div class="welcome-section">
            <h1 class="title">Selamat datang, {{ username }}! 👋</h1>
            <p class="subtitle">Dashboard Asisten Regulasi SPBE Anda</p>
          </div>
          <div class="status-badges">
            <div class="badge model-badge">
              <span class="badge-icon">🤖</span>
              <span class="badge-text">{{ stats.active_model }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="loading-state">
        <div class="spinner"></div>
        <p>Memuat data...</p>
      </div>

      <!-- Error State -->
      <div v-else-if="error" class="error-state">
        <p>{{ error }}</p>
        <button @click="fetchUserStats" class="retry-btn">Coba Lagi</button>
      </div>

      <!-- Main Content -->
      <div v-else>
        <!-- System Status -->
        <div class="system-status">
          <div class="status-item">
            <span class="status-label">RAG System</span>
            <span :class="['status-indicator', systemStatus.rag_ready ? 'online' : 'offline']">
              {{ systemStatus.checking ? '⏳' : (systemStatus.rag_ready ? '✅ Ready' : '❌ Offline') }}
            </span>
          </div>
          <div class="status-item">
            <span class="status-label">Vector Database</span>
            <span :class="['status-indicator', systemStatus.vector_db_ready ? 'online' : 'offline']">
              {{ systemStatus.checking ? '⏳' : (systemStatus.vector_db_ready ? '✅ Connected' : '❌ Disconnected') }}
            </span>
          </div>
        </div>

        <!-- Statistics Cards (Only 2) -->
        <div class="stats-grid">
          <div class="stat-card" @click="router.push('/chat')">
            <div class="stat-icon">💬</div>
            <div class="stat-info">
              <h3>{{ stats.total_conversations }}</h3>
              <p>Total Percakapan</p>
            </div>
          </div>
          
          <div class="stat-card" @click="router.push('/documents')">
            <div class="stat-icon">📄</div>
            <div class="stat-info">
              <h3>{{ stats.total_documents }}</h3>
              <p>Dokumen Tersimpan</p>
            </div>
          </div>
        </div>

        <!-- Getting Started Guide (Only for first-time users) -->
        <div v-if="isFirstTime" class="getting-started">
          <h2>🚀 Memulai dengan Asisten Regulasi SPBE</h2>
          <div class="steps">
            <div class="step">
              <div class="step-number">1</div>
              <div class="step-content">
                <h3>Upload Peraturan</h3>
                <p>Upload dokumen peraturan SPBE (Perpres, Permen, PP, dll) dalam format PDF atau TXT</p>
                <button @click="uploadDocument" class="step-btn">Upload Dokumen</button>
              </div>
            </div>
            <div class="step">
              <div class="step-number">2</div>
              <div class="step-content">
                <h3>Tanya Regulasi</h3>
                <p>Ajukan pertanyaan tentang peraturan SPBE, arsitektur, interoperabilitas, dan tata kelola TIK</p>
                <button @click="startNewChat" class="step-btn">Mulai Chat</button>
              </div>
            </div>
            <div class="step">
              <div class="step-number">3</div>
              <div class="step-content">
                <h3>Kelola Model AI</h3>
                <p>Sesuaikan model AI yang ingin Anda gunakan untuk analisis regulasi</p>
                <button @click="router.push('/models')" class="step-btn">Lihat Models</button>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Conversations (Full Width) -->
        <div class="recent-section">
          <div class="section-header">
            <h2>💬 Percakapan Terbaru</h2>
            <router-link v-if="recentConversations.length > 0" to="/chat" class="view-all">
              Lihat Semua →
            </router-link>
          </div>
          
          <div v-if="recentConversations.length > 0" class="conversations-grid">
            <div 
              v-for="conv in recentConversations" 
              :key="conv.id" 
              class="conversation-card"
              @click="navigateToConversation(conv.id)"
            >
              <div class="conv-header">
                <h3 class="conv-title">{{ conv.title }}</h3>
                <span class="conv-time">{{ timeAgo(conv.updated_at) }}</span>
              </div>
              <div class="conv-meta">
                <span class="meta-item">
                  <span class="meta-icon">💬</span>
                  {{ conv.message_count }} pesan
                </span>
              </div>
            </div>
          </div>
          
          <div v-else class="empty-conversations">
            <div class="empty-icon">💭</div>
            <h3>Belum ada percakapan</h3>
            <p>Mulai percakapan baru dengan AI assistant Anda</p>
            <button @click="startNewChat" class="start-chat-btn">
              <span class="btn-icon">💬</span>
              <span>Mulai Percakapan</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dashboard {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
}

.dashboard-container {
  max-width: 1200px;
  margin: 0 auto;
}

/* Header Section */
.header {
  margin-bottom: 2.5rem;
}

.header-content {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 20px;
  padding: 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1.5rem;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.welcome-section {
  color: white;
}

.title {
  font-size: 2rem;
  margin: 0 0 0.5rem 0;
  font-weight: 700;
  color: white;
}

.subtitle {
  font-size: 1rem;
  opacity: 0.9;
  margin: 0;
}

.status-badges {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.badge {
  background: white;
  padding: 0.5rem 1rem;
  border-radius: 12px;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.9rem;
  font-weight: 600;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.badge-icon {
  font-size: 1.2rem;
}

.badge-text {
  color: #2d3748;
}

/* Loading & Error States */
.loading-state,
.error-state {
  text-align: center;
  padding: 4rem 2rem;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.spinner {
  width: 50px;
  height: 50px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 1rem;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.error-state p {
  color: #e53e3e;
  margin-bottom: 1rem;
}

.retry-btn {
  padding: 0.75rem 1.5rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.retry-btn:hover {
  background: #5568d3;
  transform: translateY(-2px);
}

/* System Status */
.system-status {
  background: white;
  border-radius: 16px;
  padding: 1.5rem;
  margin-bottom: 2rem;
  display: flex;
  gap: 2rem;
  flex-wrap: wrap;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.status-item {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.status-label {
  font-weight: 600;
  color: #2d3748;
  font-size: 0.95rem;
}

.status-indicator {
  padding: 0.4rem 0.8rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
}

.status-indicator.online {
  background: #d4edda;
  color: #155724;
}

.status-indicator.offline {
  background: #f8d7da;
  color: #721c24;
}

/* Stats Grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
  margin-bottom: 2.5rem;
}

.stat-card {
  background: white;
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  gap: 1.5rem;
  transition: all 0.3s ease;
  cursor: pointer;
}

.stat-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 12px 35px rgba(0, 0, 0, 0.2);
}

.stat-icon {
  font-size: 3.5rem;
  line-height: 1;
}

.stat-info h3 {
  font-size: 2.5rem;
  margin: 0;
  color: #2d3748;
  font-weight: 700;
}

.stat-info p {
  margin: 0.5rem 0 0;
  color: #718096;
  font-size: 1rem;
  font-weight: 500;
}

/* Getting Started Guide */
.getting-started {
  background: white;
  border-radius: 20px;
  padding: 2.5rem;
  margin-bottom: 2.5rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.getting-started h2 {
  margin: 0 0 2rem 0;
  color: #2d3748;
  font-size: 1.5rem;
  text-align: center;
}

.steps {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 2rem;
}

.step {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 1.5rem;
  border-radius: 12px;
  background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
  transition: transform 0.2s;
}

.step:hover {
  transform: translateY(-4px);
}

.step-number {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 700;
  margin-bottom: 1rem;
}

.step-content h3 {
  margin: 0 0 0.5rem 0;
  color: #2d3748;
  font-size: 1.1rem;
}

.step-content p {
  margin: 0 0 1rem 0;
  color: #718096;
  font-size: 0.9rem;
  line-height: 1.5;
}

.step-btn {
  padding: 0.6rem 1.2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.9rem;
}

.step-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

/* Recent Conversations Section */
.recent-section {
  background: white;
  border-radius: 20px;
  padding: 2.5rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.section-header h2 {
  font-size: 1.5rem;
  margin: 0;
  color: #2d3748;
}

.view-all {
  color: #667eea;
  text-decoration: none;
  font-size: 0.95rem;
  font-weight: 600;
  transition: color 0.2s;
}

.view-all:hover {
  color: #5568d3;
}

.conversations-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1.5rem;
}

.conversation-card {
  background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
  border-radius: 12px;
  padding: 1.5rem;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid transparent;
}

.conversation-card:hover {
  transform: translateY(-4px);
  border-color: #667eea;
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.2);
}

.conv-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 1rem;
}

.conv-title {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 600;
  color: #2d3748;
  line-height: 1.4;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.conv-time {
  color: #a0aec0;
  font-size: 0.85rem;
  white-space: nowrap;
  font-weight: 500;
}

.conv-meta {
  display: flex;
  gap: 1rem;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  color: #718096;
  font-size: 0.9rem;
}

.meta-icon {
  font-size: 1rem;
}

/* Empty State */
.empty-conversations {
  text-align: center;
  padding: 3rem 2rem;
}

.empty-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-conversations h3 {
  margin: 0 0 0.5rem 0;
  color: #2d3748;
  font-size: 1.3rem;
}

.empty-conversations p {
  margin: 0 0 1.5rem 0;
  color: #718096;
  font-size: 1rem;
}

.start-chat-btn {
  padding: 1rem 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  font-size: 1rem;
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
}

.start-chat-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
}

.btn-icon {
  font-size: 1.2rem;
}

/* Responsive Design */
@media (max-width: 1024px) {
  .title {
    font-size: 1.75rem;
  }
  
  .conversations-grid {
    grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  }
}

@media (max-width: 768px) {
  .dashboard {
    padding: 1rem;
  }
  
  .header-content {
    flex-direction: column;
    align-items: flex-start;
    padding: 1.5rem;
  }
  
  .title {
    font-size: 1.5rem;
  }
  
  .subtitle {
    font-size: 0.9rem;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
    gap: 1rem;
  }
  
  .stat-card {
    padding: 1.5rem;
  }
  
  .stat-icon {
    font-size: 3rem;
  }
  
  .stat-info h3 {
    font-size: 2rem;
  }
  
  .system-status {
    flex-direction: column;
    gap: 1rem;
  }
  
  .steps {
    grid-template-columns: 1fr;
  }
  
  .conversations-grid {
    grid-template-columns: 1fr;
  }
  
  .section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }
}

@media (max-width: 480px) {
  .title {
    font-size: 1.3rem;
  }
  
  .getting-started,
  .recent-section {
    padding: 1.5rem;
  }
  
  .conversation-card {
    padding: 1.25rem;
  }
  
  .conv-title {
    font-size: 1rem;
  }
}
</style>
