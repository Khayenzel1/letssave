<template>
  <AuthShell title="Set a new password" subtitle="This signs you out on your other devices.">
    <p v-if="!token" class="text-sm text-[var(--c-over)]">This link is incomplete. Open it again from the email, or ask for a new one.</p>
    <form v-else class="flex flex-col gap-4" @submit.prevent="submit">
      <label class="block">
        <span class="label">New password (8+ characters)</span>
        <PasswordInput id="reset-password" v-model="password" autocomplete="new-password" minlength="8" required />
      </label>
      <label class="block">
        <span class="label">Type it again</span>
        <PasswordInput id="reset-password-again" v-model="again" autocomplete="new-password" minlength="8" required />
      </label>
      <p v-if="message" class="text-sm text-[var(--c-over)]">{{ message }}</p>
      <button type="submit" class="btn btn-primary w-full" :disabled="busy">
        <i :class="busy ? 'pi pi-spin pi-spinner' : 'pi pi-lock'" /> Save new password
      </button>
      <p v-if="busy && slow" class="text-xs text-[var(--c-faint)] text-center">
        The server is waking up — this can take up to a minute.
      </p>
    </form>
    <template #footer>
      Link not working? <RouterLink to="/forgot-password" class="text-[var(--c-accent)] font-semibold">Get a new one</RouterLink>
    </template>
  </AuthShell>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AuthShell from '@/components/common/AuthShell.vue'
import PasswordInput from '@/components/common/PasswordInput.vue'
import { resetPassword } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { describeApiError } from '@/utils/apiError'

const route = useRoute()
const router = useRouter()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const password = ref('')
const again = ref('')
const busy = ref(false)
const slow = ref(false)
const message = ref('')

async function submit() {
  message.value = ''
  if (password.value !== again.value) {
    message.value = "The two passwords don't match"
    return
  }
  busy.value = true
  const timer = setTimeout(() => { slow.value = true }, 4000)
  try {
    await resetPassword({ token: token.value, new_password: password.value })
    // Any sign-in on this device ended too
    useAuthStore().logout()
    useBudgetStore().clear()
    router.replace({ name: 'Login', query: { reset: '1' } })
  } catch (e) {
    message.value = describeApiError(e)
  } finally {
    clearTimeout(timer)
    slow.value = false
    busy.value = false
  }
}
</script>
