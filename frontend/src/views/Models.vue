<template>
  <div class="models-view">
    <!-- Login Warning if not authenticated -->
    <div v-if="!isAuthenticated" class="card warning-card">
      <h2>⚠️ Authentication Required</h2>
      <p>Please <router-link to="/login">login</router-link> to manage models.</p>
    </div>

    <template v-else>
      <div class="models-header">
        <h1>🧠 Model Management</h1>
        <p class="subtitle">Manage and configure AI models for RAG system</p>
      </div>

      <!-- Model Registry Section -->
      <div class="card models-list-card">
        <div class="card-header">
          <h2>📊 Available Models ({{ models.length }})</h2>
          <div class="header-actions">
            <button @click="loadModels" class="btn btn-outline btn-sm">
              <i class="icon-refresh"></i> Refresh
            </button>
          </div>
        </div>
        
        <div v-if="loading" class="loading-state">
          <div class="spinner"></div>
          <p>Loading models...</p>
        </div>

        <div v-else-if="models.length === 0" class="empty-state">
          <p>No models available</p>
        </div>

        <div v-else class="table-container">
          <table class="models-table">
            <thead>
              <tr>
                <th>Model Name</th>
                <th>Type</th>
                <th>Provider</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="model in models"
                :key="model.id"
                :class="{ 'active-model': model.id === activeModelId }"
              >
                <td>
                  <div class="model-name">
                    <span class="model-icon">{{ getModelIcon(model.type) }}</span>
                    <div>
                      <div class="name">{{ model.name }}</div>
                      <div class="model-id">{{ model.id }}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <span class="badge" :class="getTypeBadgeClass(model.type)">
                    {{ model.type }}
                  </span>
                </td>
                <td>
                  <span class="provider-badge">{{ model.provider }}</span>
                </td>
                <td>
                  <span v-if="model.id === activeModelId" class="status-badge active">
                    ✓ Active
                  </span>
                  <span v-else class="status-badge inactive">
                    Inactive
                  </span>
                </td>
                <td>
                  <div class="action-buttons">
                    <button
                      v-if="model.type !== 'Embedding Model' && model.id === activeModelId"
                      class="btn btn-sm btn-success"
                      disabled
                      title="Currently active"
                    >
                      ✓ Active
                    </button>
                    <button
                      v-else-if="model.type !== 'Embedding Model' && model.id !== activeModelId"
                      @click="setActiveModel(model.id)"
                      class="btn btn-sm btn-primary"
                      title="Click to set as active model"
                    >
                      Activate
                    </button>
                    <button
                      v-else
                      class="btn btn-sm btn-outline"
                      disabled
                      title="Embedding model (always active)"
                    >
                      System Model
                    </button>
                    <button
                      @click="showModelDetails(model)"
                      class="btn btn-sm btn-outline"
                      title="View details"
                    >
                      Details
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- API Configuration Section -->
      <div class="card api-config-card">
        <h2>🔧 API Configuration</h2>
        <div class="api-sections">
          <!-- Current Model Info -->
          <div class="api-section">
            <h3>Active Language Model</h3>
            <div class="model-info-box" v-if="activeModel">
              <div class="info-row">
                <span class="label">Model Name:</span>
                <span class="value">{{ activeModel.name }}</span>
              </div>
              <div class="info-row">
                <span class="label">Model ID:</span>
                <span class="value code">{{ activeModel.id }}</span>
              </div>
              <div class="info-row">
                <span class="label">Provider:</span>
                <span class="value">{{ activeModel.provider }}</span>
              </div>
              <div class="info-row">
                <span class="label">Type:</span>
                <span class="value badge badge-language">{{ activeModel.type }}</span>
              </div>
            </div>
            <div v-else class="empty-state">
              <p>No active model selected</p>
            </div>
          </div>

          <!-- API Endpoint Section -->
          <div class="api-section">
            <h3>API Endpoint</h3>
            <div class="endpoint-box">
              <code>{{ apiEndpoint }}</code>
              <button @click="copyEndpoint" class="btn-copy" title="Copy endpoint">
                📋 Copy
              </button>
            </div>
          </div>

          <!-- API Token Section (Read-only from Backend) -->
          <div class="api-section">
            <h3>{{ activeProvider === 'openai' ? 'OpenAI' : 'Groq' }} API Token</h3>
            <p class="help-text">
              ℹ️ Token is configured in backend environment. Contact admin to update.
            </p>
            <div class="token-box">
              <div class="token-display">
                <input
                  v-model="apiToken"
                  :type="showToken ? 'text' : 'password'"
                  class="form-input token-input"
                  readonly
                />
                <button
                  @click="showToken = !showToken"
                  class="btn-toggle-token"
                  :title="showToken ? 'Hide token' : 'Show token'"
                >
                  {{ showToken ? '🙈' : '👁️' }}
                </button>
                <button @click="copyToken" class="btn-copy" title="Copy token">
                  📋 Copy
                </button>
              </div>
              <p class="token-info">
                Status: <span :class="apiToken === '********************' ? 'text-danger' : 'text-success'">
                  {{ apiToken === '********************' ? 'Not Configured' : 'Configured' }}
                </span>
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- Test Query Section -->
      <div class="card test-query-card">
        <h2>🧪 Test Model with Query</h2>
        <div class="test-section">
          <div class="input-group">
            <label for="test-query">Enter your query to test the active model:</label>
            <textarea
              id="test-query"
              v-model="testQuery"
              class="form-textarea"
              rows="3"
              placeholder="e.g., Apa itu BSSN?"
            ></textarea>
          </div>
          <button
            @click="testApi"
            class="btn btn-primary"
            :disabled="!testQuery || isTestingApi || !activeModel"
          >
            {{ isTestingApi ? '⏳ Testing...' : '▶️ Test Query' }}
          </button>

          <!-- Test Results -->
          <div v-if="testResult" class="test-result">
            <h4>📊 Response:</h4>
            <div v-if="testResult.error" class="error-box">
              <strong>Error:</strong> {{ testResult.error }}
            </div>
            <div v-else>
              <div class="result-row">
                <span class="label">Model Used:</span>
                <span class="value code">{{ testResult.model_id }}</span>
              </div>
              <div class="result-row">
                <span class="label">Query:</span>
                <span class="value">{{ testResult.query }}</span>
              </div>
              <div class="result-row">
                <span class="label">Answer:</span>
                <div class="answer-box">{{ testResult.answer }}</div>
              </div>
              <div class="result-row">
                <span class="label">Accuracy:</span>
                <span class="value">{{ testResult.accuracy_percentage }}%</span>
              </div>
              <div class="result-row">
                <span class="label">Confidence:</span>
                <span class="badge" :class="`badge-${testResult.confidence_level}`">
                  {{ testResult.confidence_level }}
                </span>
              </div>
              <div class="result-row">
                <span class="label">Sources:</span>
                <span class="value">{{ testResult.sources_count }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Model Details Modal -->
      <div v-if="selectedModel" class="modal-overlay" @click="closeModal">
        <div class="modal-content" @click.stop>
          <div class="modal-header">
            <h2>📄 Model Details</h2>
            <button @click="closeModal" class="btn-close">
              ✕
            </button>
          </div>
          <div class="modal-body">
            <div class="detail-row">
              <span class="label">Model ID:</span>
              <span class="value code">{{ selectedModel.id }}</span>
            </div>
            <div class="detail-row">
              <span class="label">Name:</span>
              <span class="value">{{ selectedModel.name }}</span>
            </div>
            <div class="detail-row">
              <span class="label">Type:</span>
              <span class="badge" :class="getTypeBadgeClass(selectedModel.type)">
                {{ selectedModel.type }}
              </span>
            </div>
            <div class="detail-row">
              <span class="label">Provider:</span>
              <span class="value">{{ selectedModel.provider }}</span>
            </div>
            <div v-if="selectedModel.description" class="detail-row">
              <span class="label">Description:</span>
              <span class="value">{{ selectedModel.description }}</span>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useToast } from 'vue-toastification'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import axios from 'axios'

const API_BASE_URL = 'http://localhost:5000'

const toast = useToast()
const router = useRouter()
const authStore = useAuthStore()

// State
const models = ref([])
const activeModelId = ref(null)
const activeProvider = ref('groq')
const apiToken = ref('********************')
const apiEndpoint = ref('https://api.groq.com/openai/v1/chat/completions')
const showToken = ref(false)
const testQuery = ref('')
const isTestingApi = ref(false)
const testResult = ref(null)
const selectedModel = ref(null)
const loading = ref(false)

// Computed
const isAuthenticated = computed(() => authStore.isAuthenticated)

const activeModel = computed(() => {
  return models.value.find(m => m.id === activeModelId.value)
})

// Methods
const loadModels = async () => {
  if (!authStore.isAuthenticated) {
    toast.warning('Please login first')
    router.push('/login')
    return
  }
  
  loading.value = true
  try {
    const headers = { 'Authorization': `Bearer ${authStore.token}` }
    
    // Fetch models from backend API
    const response = await axios.get(`${API_BASE_URL}/api/v1/models`, { headers })
    models.value = response.data
    
    // Fetch active model
    const activeResponse = await axios.get(`${API_BASE_URL}/api/v1/models/active`, { headers })
    activeModelId.value = activeResponse.data.model_id
    activeProvider.value = activeResponse.data.active_provider || activeResponse.data.provider?.toLowerCase() || 'groq'
    
    // Fetch API token info
    const tokenResponse = await axios.get(`${API_BASE_URL}/api/v1/models/token-info`, { headers })
    apiToken.value = tokenResponse.data.api_key_masked
    activeProvider.value = tokenResponse.data.active_provider || activeProvider.value
    
    // Fetch API endpoint info
    const endpointResponse = await axios.get(`${API_BASE_URL}/api/v1/models/api-endpoint`, { headers })
    apiEndpoint.value = endpointResponse.data.endpoint || endpointResponse.data.groq_endpoint
    activeProvider.value = endpointResponse.data.provider?.toLowerCase() || activeProvider.value
    
    toast.success('Models loaded successfully')
  } catch (error) {
    console.error('Error loading models:', error)
    if (error.response?.status === 401) {
      toast.error('Session expired. Please login again.')
      authStore.logout()
      router.push('/login')
    } else {
      toast.error('Failed to load models')
    }
  } finally {
    loading.value = false
  }
}

const setActiveModel = async (modelId) => {
  try {
    const headers = { 'Authorization': `Bearer ${authStore.token}` }
    
    // Call backend API to update active model
    const response = await axios.post(`${API_BASE_URL}/api/v1/models/set-active`, { model_id: modelId }, { headers })
    
    activeModelId.value = modelId
    activeProvider.value = response.data.provider || activeProvider.value
    const modelName = models.value.find(m => m.id === modelId)?.name
    
    // Reload models to get updated endpoint and token info
    await loadModels()
    
    toast.success(`✓ Active model switched to ${modelName} (${activeProvider.value.toUpperCase()})`)
  } catch (error) {
    console.error('Error setting active model:', error)
    toast.error('Failed to switch model')
  }
}

const showModelDetails = (model) => {
  selectedModel.value = model
}

const closeModal = () => {
  selectedModel.value = null
}

const copyEndpoint = () => {
  navigator.clipboard.writeText(apiEndpoint.value)
  toast.success('📋 Endpoint copied to clipboard')
}

const copyToken = () => {
  if (apiToken.value.includes('*')) {
    toast.warning('⚠️ Token not configured in backend')
    return
  }
  navigator.clipboard.writeText(apiToken.value)
  toast.success('📋 Token copied to clipboard')
}

const testApi = async () => {
  if (!testQuery.value) {
    toast.warning('Please enter a query')
    return
  }
  
  if (!activeModel.value) {
    toast.warning('Please select an active model first')
    return
  }
  
  isTestingApi.value = true
  testResult.value = null
  
  try {
    const headers = { 'Authorization': `Bearer ${authStore.token}` }
    
    // Call backend API test endpoint
    const response = await axios.post(`${API_BASE_URL}/api/v1/models/test`, {
      query: testQuery.value,
      model_id: activeModelId.value
    }, { headers })
    
    testResult.value = response.data
    toast.success('✓ Test completed successfully')
  } catch (error) {
    console.error('Error testing API:', error)
    testResult.value = {
      error: error.message,
      details: error.response?.data || 'Unknown error'
    }
    toast.error('❌ Test failed')
  } finally {
    isTestingApi.value = false
  }
}

const getModelIcon = (type) => {
  if (type === 'Language Model') return '🤖'
  if (type === 'Embedding Model') return '📊'
  return '🔧'
}

const getTypeBadgeClass = (type) => {
  if (type === 'Language Model') return 'badge-language'
  if (type === 'Embedding Model') return 'badge-embedding'
  return 'badge-default'
}

// Lifecycle
onMounted(() => {
  if (authStore.isAuthenticated) {
    loadModels()
  } else {
    toast.info('Please login to access Models')
  }
})
</script>

<style scoped>
.models-view {
  padding: 2rem;
  max-width: 1400px;
  margin: 0 auto;
}

.warning-card {
  background: #fff3cd;
  border-left: 4px solid #ffc107;
  padding: 1.5rem;
  margin-bottom: 2rem;
}

.warning-card h2 {
  color: #856404;
  margin: 0 0 0.5rem 0;
}

.warning-card p {
  margin: 0;
  color: #856404;
}

.warning-card a {
  color: #0066cc;
  text-decoration: underline;
}

.models-header {
  margin-bottom: 2rem;
}

.models-header h1 {
  font-size: 2rem;
  font-weight: 700;
  color: #1a202c;
  margin-bottom: 0.5rem;
}

.subtitle {
  color: #718096;
  font-size: 1rem;
}

.card {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  margin-bottom: 2rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card h2 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #2d3748;
  margin-bottom: 1.5rem;
}

.card h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: #2d3748;
  margin-bottom: 1rem;
}

/* Create Model Form */
.form-row {
  display: flex;
  gap: 1rem;
  align-items: flex-end;
}

.input-group {
  flex: 1;
}

.input-group label {
  display: block;
  margin-bottom: 0.5rem;
  font-weight: 500;
  color: #4a5568;
  font-size: 0.875rem;
}

.form-input,
.form-select,
.form-textarea {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.875rem;
  transition: all 0.2s;
}

.form-input:focus,
.form-select:focus,
.form-textarea:focus {
  outline: none;
  border-color: #4299e1;
  box-shadow: 0 0 0 3px rgba(66, 153, 225, 0.1);
}

.form-textarea {
  resize: vertical;
  font-family: inherit;
}

/* Buttons */
.btn {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.875rem;
}

.btn-primary {
  background: #4299e1;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #3182ce;
}

.btn-secondary {
  background: #718096;
  color: white;
}

.btn-secondary:hover {
  background: #4a5568;
}

.btn-success {
  background: #48bb78;
  color: white;
}

.btn-outline {
  background: white;
  color: #4a5568;
  border: 1px solid #e2e8f0;
}

.btn-outline:hover {
  background: #f7fafc;
  border-color: #cbd5e0;
}

.btn-sm {
  padding: 0.5rem 1rem;
  font-size: 0.75rem;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Table */
.table-container {
  overflow-x: auto;
}

.models-table {
  width: 100%;
  border-collapse: collapse;
}

.models-table th,
.models-table td {
  padding: 1rem;
  text-align: left;
  border-bottom: 1px solid #e2e8f0;
}

.models-table th {
  font-weight: 600;
  color: #2d3748;
  font-size: 0.875rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  background: #f7fafc;
}

.models-table tbody tr {
  transition: background 0.2s;
}

.models-table tbody tr:hover {
  background: #f7fafc;
}

.models-table tbody tr.active-model {
  background: #ebf8ff;
}

.model-name {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-weight: 500;
  color: #2d3748;
}

.model-icon {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.model-icon::before {
  content: '🧠';
  font-size: 1.25rem;
}

.model-icon.icon-database::before {
  content: '💾';
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 500;
}

.badge-language {
  background: #bee3f8;
  color: #2c5282;
}

.badge-embedding {
  background: #c6f6d5;
  color: #22543d;
}

.status-badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: capitalize;
}

.status-badge.active {
  background: #c6f6d5;
  color: #22543d;
}

.status-badge.inactive {
  background: #fed7d7;
  color: #742a2a;
}

.action-buttons {
  display: flex;
  gap: 0.5rem;
}

/* API Configuration */
.api-sections {
  display: grid;
  gap: 2rem;
}

.api-section {
  padding: 1.5rem;
  background: #f7fafc;
  border-radius: 8px;
}

.model-info-box,
.token-box,
.api-test-box {
  margin-top: 1rem;
}

.info-row,
.detail-row {
  display: flex;
  gap: 1rem;
  padding: 0.75rem 0;
  border-bottom: 1px solid #e2e8f0;
}

.info-row:last-child,
.detail-row:last-child {
  border-bottom: none;
}

.info-row .label,
.detail-row .label {
  font-weight: 500;
  color: #4a5568;
  min-width: 140px;
}

.info-row .value,
.detail-row .value {
  color: #2d3748;
  flex: 1;
}

.endpoint-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex: 1;
}

.endpoint-box code {
  flex: 1;
  padding: 0.5rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.75rem;
  color: #2d3748;
}

.token-input-wrapper {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  margin-bottom: 1rem;
}

.token-input {
  flex: 1;
  font-family: 'Courier New', monospace;
}

.btn-toggle-token,
.btn-copy {
  padding: 0.75rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-toggle-token:hover,
.btn-copy:hover {
  background: #f7fafc;
  border-color: #cbd5e0;
}

.test-result {
  margin-top: 1rem;
  padding: 1rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

.test-result h4 {
  margin-bottom: 0.5rem;
  font-size: 0.875rem;
  font-weight: 600;
  color: #2d3748;
}

.test-result pre {
  background: #2d3748;
  color: #e2e8f0;
  padding: 1rem;
  border-radius: 6px;
  overflow-x: auto;
  font-size: 0.75rem;
  line-height: 1.5;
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
  padding: 2rem;
}

.modal-content {
  background: white;
  border-radius: 12px;
  max-width: 600px;
  width: 100%;
  max-height: 80vh;
  overflow-y: auto;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-header h2 {
  font-size: 1.5rem;
  font-weight: 600;
  margin: 0;
}

.btn-close {
  background: none;
  border: none;
  cursor: pointer;
  padding: 0.5rem;
  color: #718096;
  transition: color 0.2s;
}

.btn-close:hover {
  color: #2d3748;
}

.modal-body {
  padding: 1.5rem;
}

/* Icons - Using simple text icons */
i::before {
  font-style: normal;
}

.icon-plus::before { content: '➕'; }
.icon-check::before { content: '✓'; }
.icon-check-circle::before { content: '✓'; }
.icon-info::before { content: 'ℹ'; }
.icon-key::before { content: '🔑'; }
.icon-copy::before { content: '📋'; }
.icon-eye::before { content: '👁'; }
.icon-eye-off::before { content: '🙈'; }
.icon-refresh::before { content: '🔄'; }
.icon-play::before { content: '▶'; }
.icon-x::before { content: '✕'; }

/* Responsive */
@media (max-width: 768px) {
  .models-view {
    padding: 1rem;
  }

  .form-row {
    flex-direction: column;
  }

  .table-container {
    overflow-x: scroll;
  }

  .action-buttons {
    flex-direction: column;
  }
}

/* Additional Styles */
.loading-state, .empty-state {
  text-align: center;
  padding: 3rem 1rem;
  color: #718096;
}

.spinner {
  width: 40px;
  height: 40px;
  margin: 0 auto 1rem;
  border: 3px solid #e2e8f0;
  border-top-color: #4299e1;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.header-actions {
  display: flex;
  gap: 0.5rem;
}

.model-id {
  font-size: 0.75rem;
  color: #a0aec0;
  font-family: monospace;
}

.provider-badge {
  padding: 0.25rem 0.75rem;
  background: #edf2f7;
  border-radius: 6px;
  font-size: 0.75rem;
  color: #4a5568;
}

.code {
  font-family: 'Courier New', monospace;
  background: #f7fafc;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.875rem;
}

.help-text {
  font-size: 0.875rem;
  color: #718096;
  margin-bottom: 1rem;
}

.text-muted {
  color: #718096 !important; /* Gray color for muted text */
}

.text-success {
  color: #38a169 !important; /* Green for success */
}

.text-danger {
  color: #e53e3e !important; /* Red for error/not configured */
}

.endpoint-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: #f7fafc;
  padding: 0.75rem;
  border-radius: 6px;
  margin-top: 0.5rem;
}

.endpoint-box code {
  flex: 1;
  font-size: 0.875rem;
  color: #2d3748;
}

.token-display {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.token-input {
  flex: 1;
}

.btn-toggle-token, .btn-copy {
  padding: 0.5rem;
  background: #edf2f7;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.btn-toggle-token:hover, .btn-copy:hover {
  background: #e2e8f0;
}

.token-info {
  font-size: 0.875rem;
  margin: 0;
}

.answer-box {
  background: #f7fafc;
  padding: 1rem;
  border-radius: 6px;
  margin-top: 0.5rem;
  white-space: pre-wrap;
}

.result-row {
  margin-bottom: 1rem;
}

.result-row .label {
  font-weight: 600;
  color: #4a5568;
  display: block;
  margin-bottom: 0.25rem;
}

.error-box {
  background: #fff5f5;
  border-left: 4px solid #fc8181;
  padding: 1rem;
  border-radius: 6px;
  color: #c53030;
}

.badge-low {
  background: #fed7d7;
  color: #c53030;
}

.badge-medium {
  background: #feebc8;
  color: #c05621;
}

.badge-high {
  background: #c6f6d5;
  color: #2f855a;
}
</style>

