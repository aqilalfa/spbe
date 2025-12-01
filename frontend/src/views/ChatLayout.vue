<script setup>
import { ref } from 'vue'
import { RouterView } from 'vue-router'
import ChatHistory from '../components/ChatHistory.vue'

const showSidebar = ref(true)

const toggleSidebar = () => {
  showSidebar.value = !showSidebar.value
}
</script>

<template>
  <div class="chat-layout">
    <!-- Mobile Menu Button -->
    <button class="mobile-menu-btn" @click="toggleSidebar">
      {{ showSidebar ? '✕' : '☰' }}
    </button>
    
    <!-- Sidebar -->
    <aside 
      class="chat-sidebar"
      :class="{ show: showSidebar }"
    >
      <ChatHistory />
    </aside>
    
    <!-- Main Content -->
    <main class="chat-main">
      <RouterView />
    </main>
    
    <!-- Mobile Overlay -->
    <div 
      v-if="showSidebar" 
      class="mobile-overlay"
      @click="toggleSidebar"
    ></div>
  </div>
</template>

<style scoped>
.chat-layout {
  display: flex;
  height: calc(100vh - 60px); /* Adjust based on navbar height */
  position: relative;
  overflow: hidden;
}

.mobile-menu-btn {
  display: none;
  position: fixed;
  top: 70px;
  left: 16px;
  z-index: 101;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 20px;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.chat-sidebar {
  flex-shrink: 0;
  height: 100%;
}

.chat-main {
  flex: 1;
  height: 100%;
  overflow: hidden;
}

.mobile-overlay {
  display: none;
}

/* Mobile Responsive */
@media (max-width: 768px) {
  .mobile-menu-btn {
    display: block;
  }
  
  .chat-sidebar {
    position: fixed;
    left: -100%;
    top: 60px; /* Below navbar */
    width: 80%;
    max-width: 320px;
    height: calc(100vh - 60px);
    z-index: 100;
    transition: left 0.3s;
    box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  }
  
  .chat-sidebar.show {
    left: 0;
  }
  
  .mobile-overlay {
    display: block;
    position: fixed;
    top: 60px;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0, 0, 0, 0.5);
    z-index: 99;
  }
}
</style>
