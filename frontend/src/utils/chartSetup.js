import {
    Chart, LineElement, PointElement, BarElement, ArcElement, LinearScale, CategoryScale,
    LineController, BarController, DoughnutController,
    Tooltip, Legend, Filler,
} from 'chart.js'
import { compact, kes } from '@/utils/format'

Chart.register(LineElement, PointElement, BarElement, ArcElement, LinearScale, CategoryScale,
    LineController, BarController, DoughnutController, Tooltip, Legend, Filler)

/** Chart.js draws on a canvas and can't read CSS variables: resolve them here. */
export function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

Chart.defaults.font.family = 'Inter, system-ui, sans-serif'
Chart.defaults.font.size = 12
Chart.defaults.color = cssVar('--c-muted') || '#a7b9ad'
Chart.defaults.borderColor = cssVar('--c-border-soft') || '#1c2c24'

/** Shared options: money on the y axis, compact ticks, KES tooltips, legend at the bottom. */
export function moneyOptions(extra = {}) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
            legend: { position: 'bottom', labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
            tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${kes(ctx.parsed.y ?? ctx.parsed)}` } },
        },
        scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, ticks: { callback: (v) => compact(v) } },
        },
        ...extra,
    }
}
