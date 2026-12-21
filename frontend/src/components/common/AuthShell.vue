<template>
  <div class="min-h-full flex items-center justify-center px-4 py-10">
    <div class="w-full max-w-[420px]">
      <div class="flex items-center gap-3 mb-8">
        <span class="w-11 h-11 rounded-2xl bg-[var(--c-grow)] text-[var(--c-on-grow)] flex items-center justify-center">
          <i class="pi pi-wallet text-lg" />
        </span>
        <div>
          <p class="text-2xl font-bold num leading-none">{{ APP_NAME }}</p>
          <p class="text-sm text-[var(--c-muted)] mt-1">{{ APP_TAGLINE }}</p>
        </div>
      </div>
      <div class="card !p-6">
        <h1 class="text-[28px] leading-tight font-bold mb-1">{{ title }}</h1>
        <p v-if="subtitle" class="text-[var(--c-muted)] text-sm mb-6">{{ subtitle }}</p>
        <slot />
      </div>
      <p class="text-sm text-[var(--c-muted)] text-center mt-5"><slot name="footer" /></p>
    </div>
  </div>
</template>

<script setup>
import { APP_NAME, APP_TAGLINE } from '@/constants/brand'

defineProps({
  title:    { type: String, required: true },
  subtitle: { type: String, default: '' },
})
</script>
