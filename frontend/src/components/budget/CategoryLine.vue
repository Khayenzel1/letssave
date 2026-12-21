<template>
  <div class="flex items-center gap-1 rounded-xl" :class="active ? 'bg-[var(--c-raised)]' : ''">
    <button class="flex-1 min-w-0 text-left px-3 py-2.5 rounded-xl hover:bg-[var(--c-hover)] cursor-pointer"
            :aria-pressed="active" @click="emit('select')">
      <div class="flex items-center gap-2 text-sm mb-1.5">
        <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ background: category.color }" />
        <span class="flex-1 truncate">{{ category.name }}</span>
        <span class="num whitespace-nowrap" :class="tone === 'over' ? 'text-[var(--c-over)]' : 'text-[var(--c-muted)]'">
          {{ fmt(spent) }}<template v-if="category.monthly_limit"> / {{ fmt(category.monthly_limit) }}</template>
        </span>
      </div>
      <ProgressBar v-if="category.monthly_limit" :value="spent / category.monthly_limit" :tone="fixed ? 'accent' : tone" :height="6" />
    </button>
    <button v-if="category.id !== 'none'" class="w-10 h-10 shrink-0 rounded-lg hover:bg-[var(--c-hover)] text-[var(--c-faint)] cursor-pointer"
            :aria-label="`Edit ${category.name}`" @click="emit('edit')">
      <i class="pi pi-pencil text-xs" />
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { limitTone } from '@/composables/useMonthStats'
import ProgressBar from '@/components/common/ProgressBar.vue'
import { fmt } from '@/utils/format'

const props = defineProps({
  category: { type: Object, required: true },
  spent:    { type: Number, default: 0 },
  active:   { type: Boolean, default: false },
  fixed:    { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'edit'])
const budget = useBudgetStore()
const tone = computed(() => limitTone(props.spent, props.category.monthly_limit, budget.settings?.alert_pct))
</script>
