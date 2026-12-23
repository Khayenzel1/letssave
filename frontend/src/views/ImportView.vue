<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-[32px] font-bold leading-tight">Import M-Pesa</h1>
      <p class="text-[var(--c-muted)] max-w-2xl">
        Bring in your spending without typing it. Everything is read on this device; only the rows you save are sent to your account.
      </p>
    </div>

    <!-- Source -->
    <section class="card flex flex-col gap-4">
      <div class="grid grid-cols-3 gap-1 p-1 rounded-xl bg-[var(--c-field)] border border-[var(--c-border)] max-w-lg" role="tablist">
        <button v-for="t in TABS" :key="t.value" role="tab" :aria-selected="tab === t.value"
                class="h-10 rounded-lg text-sm font-semibold cursor-pointer"
                :class="tab === t.value ? 'bg-[var(--c-raised)]' : 'text-[var(--c-muted)]'"
                @click="tab = t.value">{{ t.label }}</button>
      </div>

      <template v-if="tab === 'sms'">
        <p class="text-sm text-[var(--c-muted)]">
          Open your messages, select the M-Pesa texts (long-press, select all), copy, and paste them here. Any number at once.
          Your bank's "Bank to M-PESA transfer" messages work too.
        </p>
        <textarea id="import-sms" v-model="smsText" class="field min-h-[180px] font-mono text-sm"
                  placeholder="QJK7ABC123 Confirmed. Ksh350.00 paid to BOLT KENYA. on 6/1/27 at 8:15 PM…" />
        <button class="btn btn-primary self-start" :disabled="!smsText.trim()" @click="readSms"><i class="pi pi-search" /> Read messages</button>
      </template>

      <template v-else-if="tab === 'pdf'">
        <p class="text-sm text-[var(--c-muted)]">
          Get a statement from the M-PESA app or by dialling *334#. It arrives as a PDF with a password (usually your ID number).
        </p>
        <div class="grid sm:grid-cols-[minmax(0,1fr)_minmax(0,220px)] gap-3">
          <label class="block">
            <span class="label">Statement PDF</span>
            <input id="import-pdf" type="file" accept="application/pdf,.pdf" class="field" @change="pdfFile = $event.target.files[0]">
          </label>
          <label class="block">
            <span class="label">PDF password</span>
            <PasswordInput id="import-pdf-password" v-model="pdfPassword" autocomplete="off" />
          </label>
        </div>
        <button class="btn btn-primary self-start" :disabled="!pdfFile || reading" @click="readPdf">
          <i :class="reading ? 'pi pi-spin pi-spinner' : 'pi pi-file-pdf'" /> Read statement
        </button>
      </template>

      <template v-else>
        <p class="text-sm text-[var(--c-muted)]">A CSV with Receipt, Completion Time, Details, Paid In and Withdrawn columns, or Date, Description and Amount.</p>
        <input id="import-csv" type="file" accept=".csv,text/csv" class="field" @change="readCsv">
      </template>

      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
    </section>

    <!-- Review -->
    <section v-if="rows.length" class="card !px-3">
      <div class="flex flex-wrap items-center gap-3 px-3 mb-3">
        <h2 class="text-lg font-bold flex-1 min-w-[180px]">
          {{ rows.length }} found · {{ selected.length }} to save
        </h2>
        <button v-if="budget.aiEnabled && unsorted.length" class="btn btn-ghost" :disabled="sorting" @click="sortWithAi">
          <i :class="sorting ? 'pi pi-spin pi-spinner' : 'pi pi-sparkles'" /> Sort {{ unsorted.length }} with AI
        </button>
      </div>
      <label v-if="unsorted.length" class="flex items-center gap-2 text-sm px-3 mb-3 w-fit cursor-pointer">
        <input id="import-only-unsorted" v-model="onlyUnsorted" type="checkbox" class="w-4 h-4 accent-[var(--c-grow)]">
        Show only the {{ unsorted.length }} that need a category
      </label>
      <p v-if="dupCount" class="text-sm text-[var(--c-muted)] px-3 mb-2">{{ dupCount }} already saved earlier, so they're unticked.</p>
      <p v-if="loanCount || repayCount" class="text-sm text-[var(--c-muted)] px-3 mb-2">
        Fuliza goes to {{ fulizaPot ? `your ${fulizaPot.name} debt` : 'a new Fuliza debt' }}:
        {{ loanCount }} loans add to what you owe, {{ repayCount }} repayments bring it down.
      </p>

      <p v-if="rows.some((r) => r.bank)" class="text-sm text-[var(--c-muted)] px-3 mb-2">
        Sent money from the bank to your own M-Pesa? Untick it: it's still your money, not spending.
      </p>

      <ul class="flex flex-col">
        <li v-for="r in shownRows.slice(first, first + pageRows)" :key="r.ref"
            class="grid grid-cols-[auto_minmax(0,1fr)] sm:grid-cols-[auto_minmax(0,1fr)_minmax(0,220px)] gap-x-3 gap-y-2 items-center px-3 py-3 border-t border-[var(--c-border-soft)]"
            :class="{ 'opacity-50': !r.on }">
          <input :id="`import-on-${r.ref}`" v-model="r.on" type="checkbox" class="w-5 h-5 accent-[var(--c-grow)]" :aria-label="`Save ${r.party}`">
          <label :for="`import-on-${r.ref}`" class="min-w-0 cursor-pointer">
            <span class="flex justify-between gap-2">
              <span class="font-medium truncate">{{ r.party }}</span>
              <span class="num font-semibold whitespace-nowrap" :class="r.kind === 'income' ? 'text-[var(--c-grow)]' : ''">
                {{ r.kind === 'income' ? '+' : '−' }}{{ fmt(r.amount) }}
              </span>
            </span>
            <span class="block text-[13px] text-[var(--c-faint)]">{{ dayLabel(r.date) }} · {{ r.ref }}<template v-if="r.bank"> · from the bank</template><template v-if="r.fee"> · {{ splitsFee(r) ? `${fmt(r.fee)} fee logged separately` : `includes ${fmt(r.fee)} fee` }}</template><template v-if="r.dup"> · already saved</template><template v-if="r.fuliza === 'loan'"> · Fuliza loan</template><template v-if="r.fuliza === 'repay'"> · Fuliza repayment</template></span>
          </label>
          <select :id="`import-target-${r.ref}`" v-model="r.target" class="field col-span-2 sm:col-span-1 !min-h-[40px] !py-2"
                  :class="{ '!border-[var(--c-warn)]': r.on && !r.target }" :aria-label="`Category for ${r.party}`">
            <option value="">Needs a category</option>
            <optgroup label="Spending">
              <option v-for="c in budget.variableCategories" :key="c.id" :value="`c:${c.id}`">{{ c.name }}</option>
            </optgroup>
            <optgroup label="Fixed costs">
              <option v-for="c in budget.fixedCategories" :key="c.id" :value="`c:${c.id}`">{{ c.name }}</option>
            </optgroup>
            <optgroup label="Savings and debt">
              <option v-for="p in budget.pots" :key="p.id" :value="`p:${p.id}`">{{ r.kind === 'income' ? 'From' : 'To' }} {{ p.name }}</option>
              <option v-if="!fulizaPot" :value="NEW_FULIZA">{{ r.kind === 'income' ? 'Borrowed: new Fuliza debt' : 'Paid: new Fuliza debt' }}</option>
            </optgroup>
            <option value="income">Income</option>
          </select>
        </li>
      </ul>
      <Paginator v-if="shownRows.length > pageRows" v-model:first="first" v-model:rows="pageRows" :totalRecords="shownRows.length"
                 :rowsPerPageOptions="[25, 50, 100]" class="mt-2"
                 template="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" />

      <div class="flex flex-wrap items-center gap-3 px-3 pt-4 border-t border-[var(--c-border-soft)]">
        <label class="flex items-center gap-2 text-sm text-[var(--c-muted)] flex-1 min-w-[220px]">
          <input id="import-learn" v-model="learn" type="checkbox" class="w-4 h-4 accent-[var(--c-grow)]">
          Remember these payees for next time
        </label>
        <button class="btn btn-ghost" @click="rows = []">Clear</button>
        <button class="btn btn-primary" :disabled="!selected.length || saving" @click="save">
          <i :class="saving ? 'pi pi-spin pi-spinner' : 'pi pi-check'" />
          {{ progress ? `Saving ${progress}` : `Save ${selected.length}` }}
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import PasswordInput from '@/components/common/PasswordInput.vue'
import { ref, computed, watch } from 'vue'
import Paginator from 'primevue/paginator'
import { useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { getKnownRefs, aiCategorize } from '@/services/api'
import { describeApiError } from '@/utils/apiError'
import { parseSms, parseStatementText, parseCsv, suggestTarget } from '@/utils/mpesa'
import { dayLabel, fmt } from '@/utils/format'

const TABS = [
  { value: 'sms', label: 'Paste SMS' },
  { value: 'pdf', label: 'Statement' },
  { value: 'csv', label: 'CSV' },
]

const budget = useBudgetStore()
const txs = useTransactionsStore()
const toast = useToast()
const router = useRouter()

const tab = ref('sms')
const smsText = ref('')
const pdfFile = ref(null)
const pdfPassword = ref('')
const reading = ref(false)
const sorting = ref(false)
const saving = ref(false)
const progress = ref('')
const onlyUnsorted = ref(false)
const first = ref(0)
const pageRows = ref(50)
const shownRows = computed(() => (onlyUnsorted.value ? rows.value.filter((r) => r.on && !r.target) : rows.value))
const learn = ref(true)
const problem = ref('')
const rows = ref([])
watch([onlyUnsorted, rows], () => { first.value = 0 })
const source = ref('sms')

const selected = computed(() => rows.value.filter((r) => r.on))
const unsorted = computed(() => rows.value.filter((r) => r.on && !r.target))
const dupCount = computed(() => rows.value.filter((r) => r.dup).length)
const loanCount = computed(() => rows.value.filter((r) => r.fuliza === 'loan').length)
const repayCount = computed(() => rows.value.filter((r) => r.fuliza === 'repay').length)
const NEW_FULIZA = 'new-fuliza'
const fulizaPot = computed(() => budget.pots.find((p) => p.kind === 'debt' && /fuliza/i.test(p.name)))

async function review(parsed, from) {
  problem.value = ''
  if (!parsed.length) {
    problem.value = 'No M-Pesa transactions found in that. Check it is the full message or statement text.'
    rows.value = []
    return
  }
  source.value = from
  let known = []
  try {
    known = (await getKnownRefs(parsed.map((r) => r.ref))).data.data
  } catch { /* not fatal: the server skips duplicates on save anyway */ }
  const ctx = { categories: budget.categories, pots: budget.pots, rules: budget.rules }
  rows.value = parsed
    .sort((a, b) => b.date.localeCompare(a.date))
    .map((r) => {
      const dup = known.includes(r.ref)
      if (r.fuliza) return { ...r, dup, on: !dup, target: fulizaPot.value ? `p:${fulizaPot.value.id}` : NEW_FULIZA }
      return { ...r, dup, on: !dup, target: suggestTarget(r, ctx) }
    })
}

function readSms() {
  const parsed = parseSms(smsText.value)
  review(parsed.length ? parsed : parseStatementText(smsText.value), 'sms')
}

async function readPdf() {
  reading.value = true
  problem.value = ''
  try {
    const { pdfText } = await import('@/utils/pdfText') // pdf.js is large: load it only when needed
    review(parseStatementText(await pdfText(pdfFile.value, pdfPassword.value)), 'statement')
  } catch (e) {
    problem.value = e.message || 'Could not read that PDF.'
  } finally {
    reading.value = false
  }
}

async function readCsv(event) {
  const file = event.target.files[0]
  if (file) review(parseCsv(await file.text()), 'csv')
}

async function sortWithAi() {
  sorting.value = true
  try {
    const options = [
      ...budget.categories.map((c) => ({ id: `c:${c.id}`, name: `${c.name} (${c.group === 'fixed' ? 'fixed cost' : 'spending'})` })),
      ...budget.pots.map((p) => ({ id: `p:${p.id}`, name: `Transfer to savings: ${p.name}` })),
    ]
    const todo = rows.value.map((r, i) => ({ r, i })).filter(({ r }) => r.on && !r.target)
    const res = await aiCategorize({
      rows: todo.map(({ r, i }) => ({ i, party: r.party, amount: r.amount, kind: r.kind })),
      options,
    })
    const picks = res.data.data.picks
    let n = 0
    for (const { r, i } of todo) {
      if (picks[i]) { r.target = picks[i]; n++ }
    }
    toast.add({ severity: 'info', summary: `AI sorted ${n} of ${todo.length}`, detail: n < todo.length ? 'Pick the rest yourself.' : 'Check them before saving.', life: 4000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'AI sorting failed', detail: describeApiError(e), life: 5000 })
  } finally {
    sorting.value = false
  }
}

/** A fee isn't saved and doesn't pay off a debt, so for pots it becomes its own spending row. */
const splitsFee = (r) => !!r.fee && r.kind === 'expense' && r.target.startsWith('p:')

function feePayload(r) {
  const charges = budget.categories.find((c) => /charge/i.test(c.name))
  return { ref: `${r.ref}-FEE`, date: r.date, party: 'M-Pesa fee', note: r.party.slice(0, 200), source: source.value,
           kind: 'expense', amount: r.fee, category_id: charges?.id ?? null, learn: false }
}

function toPayload(r) {
  const base = { ref: r.ref, date: r.date, party: r.party, source: source.value, learn: learn.value }
  if (r.target === 'income') return { ...base, kind: 'income', amount: r.amount }
  if (r.target.startsWith('p:')) {
    // Money sent from M-Pesa into a pot goes in; money coming back out of it to M-Pesa comes out
    return { ...base, kind: 'move', pot_id: +r.target.slice(2), amount: r.kind === 'income' ? -r.amount : Math.round((r.amount - (r.fee || 0)) * 100) / 100 }
  }
  if (r.kind === 'income') return { ...base, kind: 'income', amount: r.amount }
  return { ...base, kind: 'expense', amount: r.amount, category_id: r.target ? +r.target.slice(2) : null, learn: learn.value && !!r.target }
}

async function save() {
  saving.value = true
  try {
    if (selected.value.some((r) => r.target === NEW_FULIZA)) {
      // Fuliza keeps its own debt pot, apart from the planned debt
      const pot = await budget.addPot({ name: 'Fuliza', kind: 'debt', target: 0 })
      for (const r of rows.value) if (r.target === NEW_FULIZA) r.target = `p:${pot.id}`
    }
    const result = await txs.bulkImport(selected.value.flatMap((r) =>
      // An already saved row is skipped by the server, so its fee must be too
      (splitsFee(r) && !r.dup ? [toPayload(r), feePayload(r)] : [toPayload(r)])), (done, all) => {
      progress.value = `${done} of ${all}`
    })
    await budget.loadAll() // pot balances (Fuliza, savings) changed
    if (learn.value) await budget.refreshRules()
    toast.add({
      severity: 'success', summary: `Saved ${result.created} transactions`,
      detail: result.skipped ? `${result.skipped} were already saved.` : undefined, life: 4000,
    })
    if (result.problems.length) {
      toast.add({ severity: 'warn', summary: 'Some rows were skipped', detail: result.problems.join('\n'), life: 8000 })
    }
    budget.viewMonth = selected.value[0].date.slice(0, 7) // newest imported month
    rows.value = []
    smsText.value = ''
    router.push('/budget')
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not saved', detail: describeApiError(e), life: 6000 })
  } finally {
    saving.value = false
    progress.value = ''
  }
}
</script>
