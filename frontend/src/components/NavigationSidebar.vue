<template>
  <nav class="sidebar">
    <div class="sidebar-header">
      <h2>📋 SPBE Assistant</h2>
    </div>

    <div class="nav-menu">
      <router-link to="/" class="nav-item" active-class="active">
        <span class="icon">📊</span>
        <span class="label">Dashboard</span>
      </router-link>

      <router-link to="/chat" class="nav-item" active-class="active">
        <span class="icon">💬</span>
        <span class="label">Chat Assistant</span>
      </router-link>

      <div class="nav-section">
        <div class="section-title">Documents</div>
        
        <router-link to="/documents/upload" class="nav-item" active-class="active">
          <span class="icon">📤</span>
          <span class="label">Upload</span>
        </router-link>

        <router-link to="/documents" class="nav-item" active-class="active">
          <span class="icon">📋</span>
          <span class="label">My Documents</span>
        </router-link>
      </div>

      <div class="nav-section">
        <div class="section-title">Configuration</div>
        
        <router-link to="/models" class="nav-item" active-class="active">
          <span class="icon">🧠</span>
          <span class="label">Models</span>
        </router-link>
      </div>
    </div>

    <div class="sidebar-footer">
      <div class="user-info">
        <div class="user-avatar">👤</div>
        <div class="user-details">
          <div class="user-name">{{ userName }}</div>
          <div class="user-role">User</div>
        </div>
      </div>
      <button @click="handleLogout" class="logout-btn">
        <span class="icon">🚪</span>
        <span class="label">Logout</span>
      </button>
    </div>
  </nav>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const userName = computed(() => authStore.user?.full_name || authStore.user?.username || 'User')

const handleLogout = () => {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.sidebar {
  width: 260px;
  height: 100vh;
  background: #2c3e50;
  color: white;
  display: flex;
  flex-direction: column;
  position: fixed;
  left: 0;
  top: 0;
  box-shadow: 2px 0 8px rgba(0,0,0,0.1);
  z-index: 100;
}

.sidebar-header {
  padding: 1.5rem;
  border-bottom: 1px solid rgba(255,255,255,0.1);
}

.sidebar-header h2 {
  font-size: 1.5rem;
  margin: 0;
  color: #3498db;
}

.nav-menu {
  flex: 1;
  padding: 1rem 0;
  overflow-y: auto;
}

.nav-section {
  margin: 1rem 0;
}

.section-title {
  padding: 0.5rem 1.5rem;
  font-size: 0.75rem;
  font-weight: bold;
  color: #95a5a6;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem 1.5rem;
  color: #ecf0f1;
  text-decoration: none;
  transition: all 0.2s;
  border-left: 3px solid transparent;
}

.nav-item:hover {
  background: rgba(255,255,255,0.1);
  border-left-color: #3498db;
}

.nav-item.active {
  background: rgba(52, 152, 219, 0.2);
  border-left-color: #3498db;
  color: white;
}

.nav-item .icon {
  font-size: 1.25rem;
  width: 24px;
  text-align: center;
}

.nav-item .label {
  font-size: 0.95rem;
}

.sidebar-footer {
  border-top: 1px solid rgba(255,255,255,0.1);
  padding: 1rem;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  margin-bottom: 0.5rem;
  background: rgba(255,255,255,0.05);
  border-radius: 8px;
}

.user-avatar {
  font-size: 2rem;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(52, 152, 219, 0.3);
  border-radius: 50%;
}

.user-details {
  flex: 1;
}

.user-name {
  font-size: 0.9rem;
  font-weight: 600;
  color: white;
}

.user-role {
  font-size: 0.75rem;
  color: #95a5a6;
}

.logout-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.75rem;
  background: rgba(231, 76, 60, 0.2);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: rgba(231, 76, 60, 0.3);
  border-color: #e74c3c;
}

.logout-btn .icon {
  font-size: 1.1rem;
}

/* Mobile responsive */
@media (max-width: 768px) {
  .sidebar {
    width: 100%;
    height: auto;
    position: relative;
  }

  .nav-menu {
    max-height: none;
  }
}
</style>
