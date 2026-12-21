<template>
  <AuthShell title="Create your account" subtitle="Your budget is private to you. Each person signs up with their own account.">
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <label class="block">
        <span class="label">Name</span>
        <input id="register-username" v-model="username" class="field" autocomplete="nickname" maxlength="80" required>
      </label>
      <label class="block">
        <span class="label">Email</span>
        <input id="register-email" v-model="email" type="email" class="field" autocomplete="email" required>
      </label>
      <label class="block">
        <span class="label">Password (8+ characters)</span>
        <PasswordInput id="register-password" v-model="password" autocomplete="new-password" minlength="8" required />
      </label>
      <p v-if="message" class="text-sm text-[var(--c-over)]">{{ message }}</p>
      <button type="submit" class="btn btn-primary w-full" :disabled="authStore.loading">
        <i :class="authStore.loading ? 'pi pi-spin pi-spinner' : 'pi pi-user-plus'" /> Create account
      </button>
    </form>
    <template #footer>
      Already have an account? <RouterLink to="/login" class="text-[var(--c-accent)] font-semibold">Sign in</RouterLink>
    </template>
  </AuthShell>
</template>

<script setup>
import PasswordInput from '@/components/common/PasswordInput.vue'
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AuthShell from '@/components/common/AuthShell.vue'

const authStore = useAuthStore()
const router = useRouter()
const username = ref('')
const email = ref('')
const password = ref('')
const message = ref('')

async function submit() {
  message.value = ''
  const res = await authStore.register(username.value.trim(), email.value.trim(), password.value)
  if (res.success) router.push('/setup')
  else message.value = res.message
}
</script>
