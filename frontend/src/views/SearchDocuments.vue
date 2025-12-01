<template>
  <div class="search-container">
    <div class="page-header">
      <h1>🔍 Search Documents</h1>
      <p>Find relevant information using AI-powered semantic search</p>
    </div>

    <!-- Search Bar -->
    <div class="search-bar">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="Search for documents, topics, or keywords..."
        @keyup.enter="performSearch"
        :disabled="documentStore.searching"
        class="search-input"
      />
      <button 
        @click="performSearch" 
        :disabled="!searchQuery.trim() || documentStore.searching"
        class="search-btn"
      >
        <span v-if="!documentStore.searching">🔍 Search</span>
        <span v-else>⏳ Searching...</span>
      </button>
    </div>

    <!-- Search Options -->
    <div class="search-options">
      <label class="option">
        <span>Results:</span>
        <select v-model.number="searchOptions.topK">
          <option :value="5">5</option>
          <option :value="10">10</option>
          <option :value="20">20</option>
        </select>
      </label>
      
      <label class="option">
        <span>Threshold:</span>
        <select v-model.number="searchOptions.threshold">
          <option :value="0.1">Low (0.1)</option>
          <option :value="0.2">Medium (0.2)</option>
          <option :value="0.3">High (0.3)</option>
          <option :value="0.5">Very High (0.5)</option>
        </select>
      </label>
    </div>

    <!-- Error Message -->
    <div v-if="documentStore.error" class="error-message">
      ❌ {{ documentStore.error }}
      <button @click="documentStore.clearError" class="close-btn">×</button>
    </div>

    <!-- Search Results -->
    <div v-if="documentStore.hasSearchResults" class="results-section">
      <div class="results-header">
        <h2>
          Found {{ documentStore.searchResults.length }} results
          <span class="search-time">({{ documentStore.searchTime.toFixed(3) }}s)</span>
        </h2>
        <p class="query-text">Query: "{{ documentStore.lastQuery }}"</p>
      </div>

      <div class="results-list">
        <div 
          v-for="(result, index) in documentStore.searchResults" 
          :key="result.chunk_id"
          class="result-card"
          @click="viewDocument(result.document_id)"
        >
          <div class="result-header">
            <div class="result-rank">#{{ index + 1 }}</div>
            <div class="result-score">
              <div class="score-bar" :style="{ width: (result.score * 100) + '%' }"></div>
              <span class="score-text">{{ (result.score * 100).toFixed(1) }}%</span>
            </div>
          </div>

          <div class="result-content">
            <p class="result-text">{{ result.text }}</p>
          </div>

          <div class="result-footer">
            <span class="doc-id">📄 {{ result.document_id.substring(0, 8) }}...</span>
            <span class="chunk-id">🧩 Chunk {{ getChunkIndex(result.metadata) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="searchPerformed && !documentStore.searching" class="empty-state">
      <div class="empty-icon">🔍</div>
      <h3>No results found</h3>
      <p>Try different keywords or lower the similarity threshold</p>
      <button @click="searchOptions.threshold = 0.1; performSearch()" class="retry-btn">
        Try with lower threshold
      </button>
    </div>

    <!-- Initial State -->
    <div v-else-if="!searchPerformed" class="initial-state">
      <div class="search-icon">🔎</div>
      <h3>Start searching your documents</h3>
      <p>Enter keywords, questions, or topics to find relevant information</p>
      
      <div class="example-queries">
        <h4>Example queries:</h4>
        <button 
          v-for="example in exampleQueries" 
          :key="example"
          @click="searchQuery = example; performSearch()"
          class="example-btn"
        >
          {{ example }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useDocumentStore } from '../stores/document'

const router = useRouter()
const documentStore = useDocumentStore()

const searchQuery = ref('')
const searchPerformed = ref(false)

const searchOptions = reactive({
  topK: 10,
  threshold: 0.2
})

const exampleQueries = [
  'machine learning types',
  'vector databases',
  'artificial intelligence applications',
  'deep learning neural networks'
]

const performSearch = async () => {
  if (!searchQuery.value.trim()) return

  searchPerformed.value = true
  
  try {
    await documentStore.searchDocuments(searchQuery.value, searchOptions)
  } catch (error) {
    console.error('Search error:', error)
  }
}

const getChunkIndex = (metadata) => {
  return metadata?.chunk_index !== undefined ? metadata.chunk_index + 1 : '?'
}

const viewDocument = (documentId) => {
  router.push(`/documents/${documentId}`)
}
</script>

<style scoped>
.search-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem;
}

.page-header {
  margin-bottom: 2rem;
  text-align: center;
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

/* Search Bar */
.search-bar {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
}

.search-input {
  flex: 1;
  padding: 1rem 1.5rem;
  font-size: 1.1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  transition: border-color 0.3s;
}

.search-input:focus {
  outline: none;
  border-color: #3498db;
}

.search-input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.search-btn {
  padding: 1rem 2rem;
  font-size: 1.1rem;
  background: #3498db;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.3s;
  white-space: nowrap;
}

.search-btn:hover:not(:disabled) {
  background: #2980b9;
}

.search-btn:disabled {
  background: #95a5a6;
  cursor: not-allowed;
}

/* Search Options */
.search-options {
  display: flex;
  gap: 2rem;
  margin-bottom: 2rem;
  flex-wrap: wrap;
}

.option {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.95rem;
  color: #7f8c8d;
}

.option select {
  padding: 0.5rem;
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  cursor: pointer;
}

/* Error Message */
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

/* Results Section */
.results-section {
  margin-top: 2rem;
}

.results-header {
  margin-bottom: 1.5rem;
}

.results-header h2 {
  font-size: 1.5rem;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.search-time {
  color: #7f8c8d;
  font-size: 1rem;
  font-weight: normal;
}

.query-text {
  color: #7f8c8d;
  font-style: italic;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.result-card {
  background: white;
  border-radius: 8px;
  padding: 1.5rem;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  transition: transform 0.2s, box-shadow 0.2s;
  cursor: pointer;
}

.result-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0,0,0,0.15);
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.result-rank {
  font-size: 1.2rem;
  font-weight: bold;
  color: #3498db;
}

.result-score {
  flex: 1;
  max-width: 200px;
  position: relative;
  height: 24px;
  background: #ecf0f1;
  border-radius: 12px;
  overflow: hidden;
  margin-left: 1rem;
}

.score-bar {
  height: 100%;
  background: linear-gradient(90deg, #3498db, #2ecc71);
  transition: width 0.5s ease;
}

.score-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 0.85rem;
  font-weight: bold;
  color: #2c3e50;
}

.result-content {
  margin-bottom: 1rem;
}

.result-text {
  color: #2c3e50;
  line-height: 1.6;
  font-size: 0.95rem;
}

.result-footer {
  display: flex;
  gap: 1.5rem;
  font-size: 0.85rem;
  color: #7f8c8d;
}

/* Empty State */
.empty-state,
.initial-state {
  text-align: center;
  padding: 4rem 2rem;
}

.empty-icon,
.search-icon {
  font-size: 5rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-state h3,
.initial-state h3 {
  font-size: 1.5rem;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.empty-state p,
.initial-state p {
  color: #7f8c8d;
  margin-bottom: 1.5rem;
}

.retry-btn {
  padding: 0.75rem 1.5rem;
  background: #3498db;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: background 0.3s;
}

.retry-btn:hover {
  background: #2980b9;
}

/* Example Queries */
.example-queries {
  margin-top: 2rem;
}

.example-queries h4 {
  font-size: 1rem;
  color: #7f8c8d;
  margin-bottom: 1rem;
}

.example-btn {
  display: inline-block;
  padding: 0.5rem 1rem;
  margin: 0.25rem;
  background: #ecf0f1;
  border: 1px solid #bdc3c7;
  border-radius: 20px;
  cursor: pointer;
  font-size: 0.9rem;
  color: #2c3e50;
  transition: all 0.2s;
}

.example-btn:hover {
  background: #3498db;
  color: white;
  border-color: #3498db;
}

/* Responsive */
@media (max-width: 768px) {
  .search-container {
    padding: 1rem;
  }

  .search-bar {
    flex-direction: column;
  }

  .search-btn {
    width: 100%;
  }

  .search-options {
    justify-content: space-between;
  }

  .result-score {
    max-width: 120px;
  }

  .result-footer {
    flex-direction: column;
    gap: 0.5rem;
  }
}
</style>
