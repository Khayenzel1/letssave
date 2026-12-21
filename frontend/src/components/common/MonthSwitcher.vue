<template>
  <div class="inline-flex items-center gap-1 bg-[var(--c-panel)] border border-[var(--c-border-soft)] rounded-xl p-1">
    <button class="w-10 h-10 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer" aria-label="Previous month"
            @click="emit('update:modelValue', addMonths(modelValue, -1))">
      <i class="pi pi-chevron-left text-sm" />
    </button>
    <button class="px-3 h-10 rounded-lg font-semibold num min-w-[104px] cursor-pointer hover:bg-[var(--c-hover)]"
            :title="modelValue === now ? 'This month' : 'Back to this month'"
            @click="emit('update:modelValue', now)">
      {{ monthLabel(modelValue) }}
    </button>
    <button class="w-10 h-10 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer" aria-label="Next month"
            @click="emit('update:modelValue', addMonths(modelValue, 1))">
      <i class="pi pi-chevron-right text-sm" />
    </button>
  </div>
</template>

<script setup>
import { addMonths, monthLabel, thisMonth } from '@/utils/format'

defineProps({ modelValue: { type: String, required: true } })
const emit = defineEmits(['update:modelValue'])
const now = thisMonth()
</script>
