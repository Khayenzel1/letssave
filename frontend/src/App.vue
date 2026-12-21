<template>
  <div id="app-root" class="min-h-full bg-[var(--c-inset)]">
    <RouterView />
    <Toast position="bottom-center" />
    <ConfirmDialog />
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { RouterView } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import Toast from 'primevue/toast'
import ConfirmDialog from 'primevue/confirmdialog'

const authStore = useAuthStore()

onMounted(async () => {
  // Silently restore the user profile if a token exists
  if (authStore.token && !authStore.user) {
    await authStore.fetchUser()
  }
})
</script>
