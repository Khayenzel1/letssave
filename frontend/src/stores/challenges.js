import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getChallenges, createChallenge, updateChallenge, deleteChallenge } from '@/services/api'

/** Weekly savings challenges. A week is "done" when a move into the pot carries the ref wk-<id>-<week>. */
export const useChallengesStore = defineStore('challenges', () => {
    const items = ref([])

    async function fetchAll() {
        items.value = (await getChallenges()).data.data
    }
    async function add(data) {
        const ch = (await createChallenge(data)).data.data
        items.value.push(ch)
        return ch
    }
    async function save(id, data) {
        const ch = (await updateChallenge(id, data)).data.data
        items.value = items.value.map((c) => (c.id === id ? ch : c))
        return ch
    }
    async function remove(id) {
        await deleteChallenge(id)
        items.value = items.value.filter((c) => c.id !== id)
    }

    return { items, fetchAll, add, save, remove }
})

export const weekRef = (challengeId, n) => `wk-${challengeId}-${n}`
/** The aim for week n: flat = same every week, otherwise the ladder (reversed = biggest first). */
export const weekAmount = (ch, n) => (ch.flat ? ch.step : ch.step * (ch.reverse ? ch.weeks + 1 - n : n))
export const challengeTotal = (ch) => (ch.flat ? ch.step * ch.weeks : (ch.step * ch.weeks * (ch.weeks + 1)) / 2)
