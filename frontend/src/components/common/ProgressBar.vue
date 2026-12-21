<template>
  <div class="bar relative" :style="{ height: `${height}px` }" role="progressbar"
       :aria-valuenow="Math.round(clamped * 100)" aria-valuemin="0" aria-valuemax="100">
    <i :style="{ width: `${clamped * 100}%`, background: toneVar(tone) }" />
    <span v-if="marker != null"
          class="absolute top-[-3px] bottom-[-3px] w-[2px] rounded bg-[var(--c-text)] opacity-70"
          :style="{ left: `calc(${Math.min(1, Math.max(0, marker)) * 100}% - 1px)` }"
          title="Today" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { toneVar } from '@/composables/useMonthStats'

const props = defineProps({
  value:  { type: Number, default: 0 },   // 0..1
  tone:   { type: String, default: 'grow' },
  height: { type: Number, default: 8 },
  marker: { type: Number, default: null }, // 0..1, draws a "today" line
})
const clamped = computed(() => Math.min(1, Math.max(0, props.value || 0)))
</script>
