<template>
  <div class="flex min-h-full relative">

    <!-- ── Sidebar (desktop) ─────────────────────────── -->
    <aside v-if="!isMobile"
           class="fixed top-0 left-0 bottom-0 w-60 bg-[var(--c-panel)] border-r border-[var(--c-border-soft)] flex flex-col z-[50]">
      <div class="flex items-center gap-3 px-6 py-6">
        <span class="w-9 h-9 rounded-xl bg-[var(--c-grow)] text-[var(--c-on-grow)] flex items-center justify-center">
          <i class="pi pi-wallet" />
        </span>
        <span class="text-xl font-bold num">{{ APP_NAME }}</span>
      </div>

      <nav class="flex-1 flex flex-col gap-1 px-3">
        <RouterLink v-for="item in sideItems" :key="item.name" :to="item.to"
                    :class="[
                      'flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium no-underline transition-colors',
                      route.name === item.name
                        ? 'bg-[var(--c-raised)] text-[var(--c-text)]'
                        : 'text-[var(--c-muted)] hover:bg-[var(--c-hover)] hover:text-[var(--c-text)]'
                    ]">
          <i :class="[item.icon, 'w-5 text-center']" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <div class="p-3">
        <button class="btn btn-primary w-full" @click="openTransaction()"><i class="pi pi-plus" /> Add transaction</button>
      </div>
      <div class="border-t border-[var(--c-border-soft)] px-4 py-4 flex items-center gap-2">
        <div class="w-9 h-9 rounded-full bg-[var(--c-raised)] flex items-center justify-center font-bold text-sm shrink-0">
          {{ userInitial }}
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-sm font-semibold truncate">{{ authStore.user?.username }}</p>
          <p class="text-xs text-[var(--c-faint)] truncate">{{ authStore.user?.email }}</p>
        </div>
        <button class="w-9 h-9 rounded-lg hover:bg-[var(--c-hover)] text-[var(--c-muted)] cursor-pointer"
                v-tooltip.top="'Sign out'" aria-label="Sign out" @click="handleLogout">
          <i class="pi pi-sign-out" />
        </button>
      </div>
    </aside>

    <!-- ── Main area ─────────────────────────────────── -->
    <div class="flex-1 flex flex-col" :class="{ 'ml-60': !isMobile }">
      <header class="sticky top-0 z-[40] flex items-center gap-2 px-4 md:px-8 py-3 bg-[var(--c-inset)]/95 backdrop-blur border-b border-[var(--c-border-soft)]"
              style="padding-top: max(12px, env(safe-area-inset-top))">
        <span v-if="isMobile" class="flex items-center gap-2 font-bold num text-lg">
          <i class="pi pi-wallet text-[var(--c-grow)]" /> {{ APP_NAME }}
        </span>
        <span v-else class="text-sm text-[var(--c-muted)]">{{ greeting }}</span>
        <span class="flex-1" />
        <RouterLink to="/import" class="btn btn-ghost !min-h-[40px] !px-3 no-underline" v-tooltip.bottom="'Import M-Pesa'">
          <i class="pi pi-download" /><span class="hidden sm:inline">Import</span>
        </RouterLink>
        <button class="relative w-11 h-11 rounded-xl hover:bg-[var(--c-hover)] cursor-pointer" aria-label="Alerts"
                @click="alertsOpen = true">
          <i class="pi pi-bell text-lg" />
          <span v-if="alerts.length"
                class="absolute top-1.5 right-1.5 min-w-[18px] h-[18px] px-1 rounded-full text-[11px] font-bold flex items-center justify-center text-[#1a0806]"
                :style="{ background: alerts[0].level === 'over' ? 'var(--c-over)' : alerts[0].level === 'warn' ? 'var(--c-warn)' : 'var(--c-accent)' }">
            {{ alerts.length }}
          </span>
        </button>
        <RouterLink v-if="isMobile" to="/settings" class="w-11 h-11 rounded-xl hover:bg-[var(--c-hover)] flex items-center justify-center text-[var(--c-text)]" aria-label="Settings">
          <i class="pi pi-cog text-lg" />
        </RouterLink>
      </header>

      <main class="flex-1 w-full max-w-5xl mx-auto px-4 md:px-8 pt-5 pb-32 md:pb-12">
        <StateMessage v-if="budget.error && !budget.loaded" tone="error" icon="pi pi-exclamation-triangle"
                      title="Couldn't load your budget" :detail="budget.error">
          <button class="btn btn-primary" @click="budget.loadAll()"><i class="pi pi-refresh" /> Try again</button>
        </StateMessage>
        <div v-else-if="!budget.loaded" class="flex flex-col items-center py-24 text-[var(--c-muted)] gap-3">
          <i class="pi pi-spin pi-spinner text-3xl" />
          <p>Loading your budget…</p>
          <p v-if="slow" class="text-sm text-[var(--c-faint)] max-w-xs text-center">The server is waking up. This can take up to a minute the first time.</p>
        </div>
        <RouterView v-else v-slot="{ Component }">
          <Transition name="fade" mode="out-in">
            <component :is="Component" />
          </Transition>
        </RouterView>
      </main>
    </div>

    <!-- ── Bottom nav + add button (mobile) ──────────── -->
    <template v-if="isMobile">
      <button class="fixed right-4 z-[45] w-14 h-14 rounded-2xl bg-[var(--c-grow)] text-[var(--c-on-grow)] shadow-lg cursor-pointer"
              style="bottom: calc(76px + env(safe-area-inset-bottom))" aria-label="Add transaction"
              @click="openTransaction()">
        <i class="pi pi-plus text-xl" />
      </button>
      <nav class="fixed bottom-0 left-0 right-0 z-[45] bg-[var(--c-panel)] border-t border-[var(--c-border-soft)] grid grid-cols-5"
           style="padding-bottom: env(safe-area-inset-bottom)">
        <RouterLink v-for="item in navItems" :key="item.name" :to="item.to"
                    :class="[
                      'flex flex-col items-center justify-center gap-1 py-2.5 min-h-[60px] no-underline text-[11px] font-medium',
                      route.name === item.name ? 'text-[var(--c-grow)]' : 'text-[var(--c-faint)]'
                    ]">
          <i :class="[item.icon, 'text-[18px]']" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>
    </template>

    <TransactionDialog v-model:visible="txDialog.open" :tx="txDialog.tx" :preset="txDialog.preset" />
    <AlertsPanel v-model:visible="alertsOpen" :alerts="alerts" />

    <!-- Undo bar -->
    <Transition name="fade">
      <div v-if="undo.pending.value"
           class="fixed left-1/2 -translate-x-1/2 z-[60] flex items-center gap-4 px-4 py-2 rounded-xl bg-[var(--c-raised)] border border-[var(--c-border)] shadow-xl"
           :style="{ bottom: isMobile ? 'calc(150px + env(safe-area-inset-bottom))' : '24px' }">
        <span class="text-sm">{{ undo.pending.value.message }}</span>
        <button class="text-[var(--c-accent)] font-semibold text-sm min-h-[36px] cursor-pointer" @click="undo.run()">Undo</button>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, reactive, computed, provide, onMounted, onUnmounted } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { useAlerts } from '@/composables/useAlerts'
import { useUndo } from '@/composables/useUndo'
import { APP_NAME } from '@/constants/brand'
import TransactionDialog from '@/components/transactions/TransactionDialog.vue'
import AlertsPanel from '@/components/common/AlertsPanel.vue'
import StateMessage from '@/components/common/StateMessage.vue'

const route     = useRoute()
const router    = useRouter()
const authStore = useAuthStore()
const budget    = useBudgetStore()
const alerts    = useAlerts()
const undo      = useUndo()

const isMobile   = ref(window.innerWidth < 768)
const alertsOpen = ref(false)
const slow       = ref(false)

const navItems = [
  { name: 'Home',     to: '/',         icon: 'pi pi-home',        label: 'Home' },
  { name: 'Budget',   to: '/budget',   icon: 'pi pi-chart-bar',   label: 'Budget' },
  { name: 'Goals',    to: '/goals',    icon: 'pi pi-flag',        label: 'Goals' },
  { name: 'Plan',     to: '/plan',     icon: 'pi pi-check-square', label: 'Plan' },
  { name: 'Insights', to: '/insights', icon: 'pi pi-chart-line',  label: 'Insights' },
]
const sideItems = [
  ...navItems,
  { name: 'Import',   to: '/import',   icon: 'pi pi-download', label: 'Import M-Pesa' },
  { name: 'Settings', to: '/settings', icon: 'pi pi-cog',      label: 'Settings' },
]

const userInitial = computed(() => authStore.user?.username?.[0]?.toUpperCase() || '?')
const greeting = computed(() => {
  const h = new Date().getHours()
  const part = h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
  return `${part}, ${authStore.user?.username || ''}`
})

// One add/edit dialog for the whole app; views call inject('openTransaction')
const txDialog = reactive({ open: false, tx: null, preset: null })
function openTransaction(tx = null, preset = null) {
  txDialog.tx = tx
  txDialog.preset = preset
  txDialog.open = true
}
provide('openTransaction', openTransaction)

function handleLogout() {
  authStore.logout()
  budget.clear()
  router.push('/login')
}
function onResize() { isMobile.value = window.innerWidth < 768 }

onMounted(async () => {
  window.addEventListener('resize', onResize)
  if (!budget.loaded) {
    const timer = setTimeout(() => { slow.value = true }, 5000)
    await budget.loadAll()
    clearTimeout(timer)
  }
})
onUnmounted(() => window.removeEventListener('resize', onResize))
</script>
