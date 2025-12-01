import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import Login from '../views/Login.vue'
import UploadPreview from '../views/UploadPreview.vue'
import DocumentsList from '../views/DocumentsList.vue'
import DocumentDetail from '../views/DocumentDetail.vue'
import ChatLayout from '../views/ChatLayout.vue'
import Chat from '../views/Chat.vue'
import Models from '../views/Models.vue'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/chat',
    component: ChatLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'Chat',
        component: Chat
      },
      {
        path: ':id',
        name: 'ChatConversation',
        component: Chat
      }
    ]
  },
  {
    path: '/documents/upload',
    name: 'UploadDocument',
    component: UploadPreview,
    meta: { requiresAuth: true }
  },
  {
    path: '/documents',
    name: 'DocumentsList',
    component: DocumentsList,
    meta: { requiresAuth: true }
  },
  {
    path: '/documents/:id',
    name: 'DocumentDetail',
    component: DocumentDetail,
    meta: { requiresAuth: true }
  },
  {
    path: '/models',
    name: 'Models',
    component: Models,
    meta: { requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Navigation guard for authentication
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
