import { ref } from 'vue'

// Module-level so every component shares the one undo bar (shown by AppLayout)
const pending = ref(null) // { message, action }
let timer = null

/** Offer "Undo" for a few seconds after something destructive. */
export function useUndo() {
    function offer(message, action, ms = 7000) {
        clearTimeout(timer)
        pending.value = { message, action }
        timer = setTimeout(() => { pending.value = null }, ms)
    }
    async function run() {
        const p = pending.value
        pending.value = null
        clearTimeout(timer)
        if (p) await p.action()
    }
    function dismiss() {
        pending.value = null
        clearTimeout(timer)
    }
    return { pending, offer, run, dismiss }
}
