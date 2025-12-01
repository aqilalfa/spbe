<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import NavigationSidebar from './components/NavigationSidebar.vue'

const route = useRoute()

// Show sidebar for all routes except login
const showSidebar = computed(() => route.path !== '/login')
</script>

<template>
  <div id="app">
    <div class="app-layout" :class="{ 'with-sidebar': showSidebar }">
      <NavigationSidebar v-if="showSidebar" />
      <div class="main-content">
        <router-view />
      </div>
    </div>
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  background-color: #f5f7fa;
  overflow-x: hidden;
}

#app {
  min-height: 100vh;
  width: 100%;
}

.app-layout {
  min-height: 100vh;
  display: flex;
}

.app-layout.with-sidebar .main-content {
  margin-left: 260px;
  flex: 1;
  width: calc(100% - 260px);
}

.main-content {
  flex: 1;
  width: 100%;
  min-height: 100vh;
}

/* Scrollbar styling for desktop */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: #555;
}

/* Mobile responsive */
@media (max-width: 768px) {
  .app-layout.with-sidebar .main-content {
    margin-left: 0;
    width: 100%;
  }

  ::-webkit-scrollbar {
    width: 4px;
    height: 4px;
  }
}
</style>
