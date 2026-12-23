<template>
  <div>
    <button type="button" class="btn btn-ghost w-full" :disabled="busy || sent" @click="resend">
      <i :class="busy ? 'pi pi-spin pi-spinner' : sent ? 'pi pi-check' : 'pi pi-envelope'" />
      {{ sent ? 'Sent. Check your email' : 'Send the link again' }}
    </button>
    <p v-if="message" class="text-sm text-[var(--c-over)] mt-2">{{ message }}</p>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { resendConfirmation } from '@/services/api'
import { describeApiError } from '@/utils/apiError'

const props = defineProps({ email: { type: String, required: true } })
const busy = ref(false)
const sent = ref(false)
const message = ref('')

async function resend() {
  busy.value = true
  message.value = ''
  try {
    await resendConfirmation(props.email)
    sent.value = true
    setTimeout(() => { sent.value = false }, 60000)
  } catch (e) {
    message.value = describeApiError(e)
  } finally {
    busy.value = false
  }
}
</script>
