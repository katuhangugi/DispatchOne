<template>
  <div id="dispatchone-app">
    <!-- 全局顶部导航条 -->
    <Navbar />

    <!-- 路由视图 -->
    <router-view v-slot="{ Component }">
      <transition name="page-fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>

    <!-- 全局提示框 -->
    <Toast />
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import Navbar from './components/common/Navbar.vue'
import Toast from './components/common/Toast.vue'
import { useAuthStore } from './stores/auth'

const authStore = useAuthStore()

onMounted(async () => {
  await authStore.checkBackendHealth()
  if (authStore.token) {
    await authStore.fetchMe()
  }
})
</script>

<style>
#dispatchone-app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.2s ease;
}

.page-fade-enter-from,
.page-fade-leave-to {
  opacity: 0;
}
</style>
