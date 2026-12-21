<template>
  <div class="flex flex-col items-center justify-center py-16 text-center">
    <div class="w-16 h-16 rounded-2xl flex items-center justify-center mb-4 border"
         :class="tone === 'error' ? 'bg-[var(--c-danger-bg)] border-[var(--c-danger-border)]' : 'bg-[var(--c-raised)] border-[var(--c-border)]'">
      <i :class="[icon, 'text-3xl', tone === 'error' ? 'text-[var(--c-over)]' : 'text-[var(--c-faint)]']" />
    </div>
    <h3 class="text-lg font-semibold">{{ title }}</h3>
    <p v-if="detail" class="text-sm text-[var(--c-muted)] mt-1 max-w-md">{{ detail }}</p>
    <div class="mt-5"><slot /></div>
  </div>
</template>

<script setup>
defineProps({
  title:  { type: String, required: true },
  detail: { type: String, default: '' },
  icon:   { type: String, default: 'pi pi-inbox' },
  tone:   { type: String, default: 'empty' }, // empty | error
})
</script>
