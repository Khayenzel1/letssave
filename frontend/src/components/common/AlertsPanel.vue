<template>
  <Dialog :visible="visible" modal header="Alerts" :style="{ width: 'min(480px, 96vw)' }" :dismissableMask="true"
          @update:visible="emit('update:visible', $event)">
    <p v-if="!alerts.length" class="text-[var(--c-muted)] py-6 text-center">
      Nothing to worry about right now.
    </p>
    <ul v-else class="flex flex-col gap-2">
      <li v-for="(a, i) in alerts" :key="i">
        <RouterLink :to="a.to" class="flex gap-3 p-3 rounded-xl bg-[var(--c-raised)] hover:bg-[var(--c-hover)] no-underline text-[var(--c-text)]"
                    @click="emit('update:visible', false)">
          <i :class="[ICONS[a.level], 'mt-1']" :style="{ color: COLORS[a.level] }" />
          <span>
            <span class="block font-semibold">{{ a.title }}</span>
            <span class="block text-sm text-[var(--c-muted)]">{{ a.detail }}</span>
          </span>
        </RouterLink>
      </li>
    </ul>
  </Dialog>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import Dialog from 'primevue/dialog'

defineProps({
  visible: { type: Boolean, default: false },
  alerts:  { type: Array, default: () => [] },
})
const emit = defineEmits(['update:visible'])

const ICONS = { over: 'pi pi-exclamation-circle', warn: 'pi pi-exclamation-triangle', info: 'pi pi-info-circle' }
const COLORS = { over: 'var(--c-over)', warn: 'var(--c-warn)', info: 'var(--c-accent)' }
</script>
