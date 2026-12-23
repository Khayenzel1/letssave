<template>
  <div class="flex flex-col gap-6 max-w-3xl">
    <h1 class="text-[32px] font-bold leading-tight">Settings</h1>

    <!-- Money -->
    <section class="card">
      <h2 class="text-lg font-bold mb-4">Income, chama and alerts</h2>
      <form class="grid sm:grid-cols-2 gap-4" @submit.prevent="saveMoney">
        <label class="block sm:col-span-2">
          <span class="label">Monthly take-home pay (KES)</span>
          <input id="set-income" v-model="money.income" class="field num" inputmode="numeric">
        </label>
        <label class="block">
          <span class="label">Chama: amount per round</span>
          <input id="set-chama-amount" v-model="money.chama_contribution" class="field num" inputmode="numeric">
        </label>
        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="label">Rounds a month</span>
            <input id="set-chama-rounds" v-model="money.chama_rounds" class="field num" inputmode="numeric">
          </label>
          <label class="block">
            <span class="label">Members</span>
            <input id="set-chama-members" v-model="money.chama_members" class="field num" inputmode="numeric">
          </label>
        </div>
        <label class="block">
          <span class="label">Warn when a category reaches (%)</span>
          <input id="set-alert-pct" v-model="money.alert_pct" class="field num" inputmode="numeric">
        </label>
        <label class="block">
          <span class="label">Usual payday (day of the month)</span>
          <input id="set-salary-day" v-model="money.salary_day" class="field num" inputmode="numeric">
        </label>
        <label class="block">
          <span class="label">Payday checklist due by day</span>
          <input id="set-payday" v-model="money.payday_day" class="field num" inputmode="numeric">
        </label>
        <label class="flex items-center gap-3 sm:col-span-2 text-sm">
          <input id="set-pace" v-model="money.pace_alerts" type="checkbox" class="w-5 h-5 accent-[var(--c-grow)]">
          Warn me when spending runs ahead of my pay period
        </label>
        <div class="sm:col-span-2"><button class="btn btn-primary" type="submit" :disabled="busy === 'money'"><i class="pi pi-check" /> Save</button></div>
      </form>
    </section>

    <!-- Categories -->
    <section class="card !px-3">
      <div class="flex items-center justify-between px-3 mb-2">
        <h2 class="text-lg font-bold">Categories</h2>
        <button class="btn btn-ghost !min-h-[40px]" @click="editingCategory = { group: 'variable' }"><i class="pi pi-plus" /> Add</button>
      </div>
      <button v-for="c in [...budget.variableCategories, ...budget.fixedCategories]" :key="c.id"
              class="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl hover:bg-[var(--c-hover)] text-left cursor-pointer"
              @click="editingCategory = c">
        <span class="w-2.5 h-2.5 rounded-full" :style="{ background: c.color }" />
        <span class="flex-1 truncate">{{ c.name }}</span>
        <span class="text-xs text-[var(--c-faint)]">{{ c.group === 'fixed' ? 'fixed' : 'spending' }}</span>
        <span class="num text-sm w-20 text-right">{{ fmt(c.monthly_limit) }}</span>
      </button>
    </section>

    <!-- Pots -->
    <section class="card">
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-lg font-bold">Savings pots, bills and debts</h2>
        <button class="btn btn-ghost !min-h-[40px]" @click="addPot"><i class="pi pi-plus" /> Add</button>
      </div>
      <div class="flex flex-col gap-3">
        <div v-for="p in pots" :key="p.id" class="grid grid-cols-[minmax(0,1fr)_110px] sm:grid-cols-[minmax(0,1fr)_120px_120px_auto] gap-2 items-center">
          <input :id="`pot-name-${p.id}`" v-model="p.name" class="field" aria-label="Pot name">
          <input :id="`pot-target-${p.id}`" v-model="p.target" class="field num" inputmode="numeric" aria-label="Target">
          <select :id="`pot-kind-${p.id}`" v-model="p.kind" class="field" aria-label="Kind">
            <option value="save">Savings</option>
            <option value="bill">Bill</option>
            <option value="debt">Debt</option>
          </select>
          <div class="flex gap-1">
            <button class="btn btn-ghost !px-3" :class="{ '!border-[var(--c-grow)]': p.is_goals_fund }"
                    v-tooltip.top="'Goals are paid from this pot'" :aria-pressed="p.is_goals_fund" @click="p.is_goals_fund = !p.is_goals_fund">
              <i class="pi pi-flag" :class="{ 'text-[var(--c-grow)]': p.is_goals_fund }" />
            </button>
            <button class="btn btn-ghost !px-3" aria-label="Save pot" @click="savePot(p)"><i class="pi pi-check" /></button>
            <button class="btn btn-ghost !px-3" aria-label="Delete pot" @click="removePot(p)"><i class="pi pi-trash" /></button>
          </div>
        </div>
      </div>
    </section>

    <!-- Rules -->
    <section class="card">
      <h2 class="text-lg font-bold">Remembered M-Pesa payees</h2>
      <p class="text-sm text-[var(--c-muted)] mb-3">{{ showAllPayees ? 'Everyone learned from your imports.' : 'People and shops you\'ve sent money to more than 3 times.' }} Forget one to choose again next time.</p>
      <p v-if="!payees.length" class="text-sm text-[var(--c-faint)]">{{ budget.rules.length ? 'Nobody that often yet.' : 'None yet.' }}</p>
      <ul class="flex flex-col">
        <li v-for="r in payees" :key="r.id" class="flex items-center gap-3 py-2 border-t border-[var(--c-border-soft)] first:border-0">
          <span class="flex-1 min-w-0 truncate">{{ r.pattern }}</span>
          <span class="num text-xs text-[var(--c-faint)] whitespace-nowrap">{{ r.sent }}×</span>
          <span class="text-sm text-[var(--c-muted)] truncate">{{ ruleTarget(r.target) }}</span>
          <button class="w-9 h-9 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer" :aria-label="`Forget ${r.pattern}`" @click="budget.forgetRule(r.id)">
            <i class="pi pi-times text-xs" />
          </button>
        </li>
      </ul>
      <button v-if="budget.rules.length > frequentPayees.length" class="btn btn-ghost !min-h-[40px] mt-3" @click="showAllPayees = !showAllPayees">
        {{ showAllPayees ? 'Show only frequent' : `Show all ${budget.rules.length}` }}
      </button>
    </section>

    <!-- Account -->
    <section class="card">
      <h2 class="text-lg font-bold mb-4">Account</h2>
      <form class="grid sm:grid-cols-2 gap-4" @submit.prevent="saveProfile">
        <label class="block"><span class="label">Name</span><input id="acct-name" v-model="profile.username" class="field" maxlength="80"></label>
        <label class="block"><span class="label">Email</span><input id="acct-email" v-model="profile.email" type="email" class="field"></label>
        <div class="sm:col-span-2"><button class="btn btn-ghost" type="submit"><i class="pi pi-check" /> Save profile</button></div>
      </form>
      <form class="grid sm:grid-cols-2 gap-4 mt-6" @submit.prevent="savePassword">
        <label class="block"><span class="label">Current password</span><PasswordInput id="acct-pw-old" v-model="pw.current" autocomplete="current-password" /></label>
        <label class="block"><span class="label">New password</span><PasswordInput id="acct-pw-new" v-model="pw.next" autocomplete="new-password" minlength="8" /></label>
        <div class="sm:col-span-2"><button class="btn btn-ghost" type="submit" :disabled="!pw.current || !pw.next"><i class="pi pi-lock" /> Change password</button></div>
      </form>
    </section>

    <!-- Data -->
    <section class="card">
      <h2 class="text-lg font-bold mb-1">Your data</h2>
      <p class="text-sm text-[var(--c-muted)] mb-4">Back up everything as JSON, or get your transactions as a spreadsheet.</p>
      <div class="flex flex-wrap gap-2">
        <button class="btn btn-ghost" @click="downloadJson"><i class="pi pi-download" /> Backup (JSON)</button>
        <button class="btn btn-ghost" @click="downloadCsv"><i class="pi pi-file-excel" /> Transactions (CSV)</button>
        <label class="btn btn-ghost cursor-pointer">
          <i class="pi pi-upload" /> Restore backup
          <input id="restore-file" type="file" accept=".json,application/json" class="hidden" @change="restore">
        </label>
      </div>
      <div class="flex flex-wrap gap-2 mt-6 pt-5 border-t border-[var(--c-border-soft)]">
        <button class="btn btn-ghost" @click="signOut"><i class="pi pi-sign-out" /> Sign out</button>
        <button class="btn btn-danger" @click="resetBudget"><i class="pi pi-refresh" /> Start budget over</button>
        <button class="btn btn-danger" @click="deleteOpen = true"><i class="pi pi-trash" /> Delete account</button>
      </div>
    </section>

    <CategoryDialog v-model:category="editingCategory" />

    <Dialog v-model:visible="deleteOpen" modal header="Delete your account?" :style="{ width: 'min(420px, 96vw)' }">
      <form class="flex flex-col gap-4" @submit.prevent="removeAccount">
        <p class="text-sm text-[var(--c-muted)]">This deletes your account and every transaction, goal and plan in it. It can't be undone. Download a backup first if you want one.</p>
        <label class="block"><span class="label">Your password</span><PasswordInput id="delete-password" v-model="deletePassword" autocomplete="current-password" required /></label>
        <button type="submit" class="btn btn-danger"><i class="pi pi-trash" /> Delete everything</button>
      </form>
    </Dialog>
  </div>
</template>

<script setup>
import PasswordInput from '@/components/common/PasswordInput.vue'
import { ref, reactive, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import Dialog from 'primevue/dialog'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { changePassword, exportData, importData, resetData, deleteAccount } from '@/services/api'
import { describeApiError } from '@/utils/apiError'
import { fmt, todayISO } from '@/utils/format'
import { normaliseParty } from '@/utils/mpesa'
import CategoryDialog from '@/components/budget/CategoryDialog.vue'

const authStore = useAuthStore()
const budget = useBudgetStore()
const txs = useTransactionsStore()
const toast = useToast()
const confirm = useConfirm()
const router = useRouter()

const busy = ref(null)
const editingCategory = ref(null)
const deleteOpen = ref(false)
const deletePassword = ref('')

// Remembered payees with how many times money went to them (not money received or borrowed), most often first.
// Only the list is shortened: imports still use every remembered payee.
const showAllPayees = ref(false)
const allPayees = computed(() => {
  const sent = {}
  for (const t of txs.items) {
    if (t.kind === 'income' || t.amount <= 0) continue
    const key = normaliseParty(t.party)
    sent[key] = (sent[key] || 0) + 1
  }
  return budget.rules.map((r) => ({ ...r, sent: sent[r.pattern] || 0 }))
    .sort((a, b) => b.sent - a.sent || a.pattern.localeCompare(b.pattern))
})
const frequentPayees = computed(() => allPayees.value.filter((r) => r.sent > 3))
const payees = computed(() => (showAllPayees.value ? allPayees.value : frequentPayees.value))

const money = reactive({ ...budget.settings })
const profile = reactive({ username: authStore.user?.username || '', email: authStore.user?.email || '' })
const pw = reactive({ current: '', next: '' })
const pots = ref([])
watch(() => budget.pots, (list) => { pots.value = list.map((p) => ({ ...p, target: String(p.target) })) }, { immediate: true, deep: true })

const ok = (summary) => toast.add({ severity: 'success', summary, life: 2500 })
const fail = (e) => toast.add({ severity: 'error', summary: 'Not saved', detail: describeApiError(e), life: 5000 })

async function saveMoney() {
  busy.value = 'money'
  try {
    const { pay_dates, ...rest } = money // real paydays are set on the Budget page
    await budget.saveSettings({ ...rest, income: String(money.income).replace(/,/g, ''), chama_contribution: String(money.chama_contribution).replace(/,/g, '') })
    ok('Settings saved')
  } catch (e) { fail(e) } finally { busy.value = null }
}

function ruleTarget(target) {
  if (target === 'income') return 'Income'
  if (target.startsWith('c:')) return budget.categoryById[+target.slice(2)]?.name || 'Deleted category'
  return `To ${budget.potById[+target.slice(2)]?.name || 'pot'}`
}

async function addPot() {
  try { await budget.addPot({ name: 'New pot', kind: 'save', target: 0 }) } catch (e) { fail(e) }
}
async function savePot(p) {
  try {
    await budget.savePot(p.id, { name: p.name, kind: p.kind, target: String(p.target).replace(/,/g, ''), is_goals_fund: p.is_goals_fund })
    ok(`${p.name} saved`)
  } catch (e) { fail(e) }
}
function removePot(p) {
  confirm.require({
    header: `Delete ${p.name}?`,
    message: 'Its balance and the money moves recorded for it are deleted too.',
    acceptLabel: 'Delete', rejectLabel: 'Cancel', acceptProps: { severity: 'danger' },
    accept: async () => { try { await budget.removePot(p.id) } catch (e) { fail(e) } },
  })
}

async function saveProfile() {
  try { await authStore.saveProfile({ ...profile }); ok('Profile saved') } catch (e) { fail(e) }
}
async function savePassword() {
  try {
    await changePassword({ current_password: pw.current, new_password: pw.next })
    pw.current = ''; pw.next = ''
    ok('Password changed')
  } catch (e) { fail(e) }
}

function download(filename, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
async function downloadJson() {
  try {
    const res = await exportData()
    download(`letssave-backup-${todayISO()}.json`, JSON.stringify(res.data.data, null, 2), 'application/json')
  } catch (e) { fail(e) }
}
function downloadCsv() {
  const cell = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const head = ['Date', 'Type', 'Category', 'Pot', 'Amount', 'Paid to / from', 'Note', 'Source', 'Reference']
  const lines = txs.sorted.map((t) => [
    t.date, t.kind, budget.categoryById[t.category_id]?.name, budget.potById[t.pot_id]?.name,
    t.amount, t.party, t.note, t.source, t.ref,
  ].map(cell).join(','))
  download(`letssave-transactions-${todayISO()}.csv`, [head.map(cell).join(','), ...lines].join('\n'), 'text/csv')
}
async function restore(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  let backup
  try { backup = JSON.parse(await file.text()) } catch { return fail({ response: { status: 400, data: { error: 'That file isn\'t valid JSON.' } } }) }
  confirm.require({
    header: 'Restore this backup?',
    message: 'It replaces everything currently in your budget.',
    acceptLabel: 'Restore', rejectLabel: 'Cancel',
    accept: async () => {
      try { await importData(backup); await budget.loadAll(); ok('Backup restored') } catch (e) { fail(e) }
    },
  })
}

function signOut() {
  authStore.logout()
  budget.clear()
  router.push('/login')
}
function resetBudget() {
  confirm.require({
    header: 'Start your budget over?',
    message: 'This deletes every transaction, goal, pot and plan item. Your account stays. It can\'t be undone.',
    acceptLabel: 'Delete my budget', rejectLabel: 'Cancel', acceptProps: { severity: 'danger' },
    accept: async () => {
      try {
        await resetData()
        authStore.markConfigured(false)
        budget.clear()
        router.push('/setup')
      } catch (e) { fail(e) }
    },
  })
}
async function removeAccount() {
  try {
    await deleteAccount(deletePassword.value)
    signOut()
  } catch (e) { fail(e) }
}
</script>
