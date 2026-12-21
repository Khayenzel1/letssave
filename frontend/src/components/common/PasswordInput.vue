<template>
  <div class="relative">
    <input v-bind="$attrs" :value="modelValue" :type="shown ? 'text' : 'password'" class="field !pr-12"
           @input="emit('update:modelValue', $event.target.value)">
    <button type="button"
            class="absolute right-1 top-1/2 -translate-y-1/2 w-10 h-10 rounded-lg flex items-center justify-center text-[var(--c-muted)] hover:text-[var(--c-text)] hover:bg-[var(--c-hover)] cursor-pointer"
            :aria-label="shown ? 'Hide password' : 'Show password'" :aria-pressed="shown"
            @click="shown = !shown">
      <i :class="shown ? 'pi pi-eye-slash' : 'pi pi-eye'" />
    </button>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineOptions({ inheritAttrs: false }) // id, autocomplete, required… go on the input, not the wrapper
defineProps({ modelValue: { type: String, default: '' } })
const emit = defineEmits(['update:modelValue'])
const shown = ref(false)
</script>
