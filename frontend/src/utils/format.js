/** Money, dates and months. Dates are local-time 'YYYY-MM-DD' strings throughout. */

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

const pad = (n) => String(n).padStart(2, '0')

export const fmt = (n) => Math.round(Number(n) || 0).toLocaleString('en-KE')

export const kes = (n) => `KES ${fmt(n)}`

/** 12,400 -> "12.4k" for chart axes and tight spaces */
export function compact(n) {
    const v = Math.round(Number(n) || 0)
    return Math.abs(v) >= 1000 ? `${Math.round(v / 100) / 10}k` : String(v)
}

export function todayISO() {
    const d = new Date()
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export const thisMonth = () => todayISO().slice(0, 7)

export const monthLabel = (m) => `${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`
export const monthShort = (m) => MONTHS[+m.slice(5, 7) - 1]

export function addMonths(month, delta) {
    let y = +month.slice(0, 4)
    let k = +month.slice(5, 7) - 1 + delta
    y += Math.floor(k / 12)
    k = ((k % 12) + 12) % 12
    return `${y}-${pad(k + 1)}`
}

export const daysInMonth = (m) => new Date(+m.slice(0, 4), +m.slice(5, 7), 0).getDate()

export const dayLabel = (d) => `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]}`

export const monthsOfYear = (year) => Array.from({ length: 12 }, (_, i) => `${year}-${pad(i + 1)}`)

export const pct = (part, whole) => (whole > 0 ? Math.round((part / whole) * 100) : 0)

/** Two-letter badge for a category name: "Bolt & taxis" -> "BT" */
export const initials = (name) =>
    String(name || '?').split(/[\s&]+/).filter(Boolean).map((w) => w[0]).join('').slice(0, 2).toUpperCase()

/** Date helpers for week views. Weeks run Monday to Sunday. */
const isoOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export function addDays(iso, n) {
    const d = new Date(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10))
    d.setDate(d.getDate() + n)
    return isoOf(d)
}
export function weekStart(iso = todayISO()) {
    const d = new Date(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10))
    d.setDate(d.getDate() - ((d.getDay() + 6) % 7))
    return isoOf(d)
}
export const weekLabel = (start) => `${dayLabel(start)} – ${dayLabel(addDays(start, 6))}`
export const daysBetween = (a, b) =>
    Math.round((new Date(b.slice(0, 4), b.slice(5, 7) - 1, b.slice(8, 10)) - new Date(a.slice(0, 4), a.slice(5, 7) - 1, a.slice(8, 10))) / 86400000)

/** Payday of a month: the real date if one was set, else the usual day (the last day in shorter months). */
export const payDate = (month, settings) =>
    settings.pay_dates?.[month] || `${month}-${pad(Math.min(settings.salary_day || 25, daysInMonth(month)))}`
/** The month whose payday started the pay period that a date falls in. */
export const payMonthOf = (iso, settings) =>
    iso >= payDate(iso.slice(0, 7), settings) ? iso.slice(0, 7) : addMonths(iso.slice(0, 7), -1)
