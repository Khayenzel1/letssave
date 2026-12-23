/**
 * M-Pesa parsing. Everything runs in the browser, so statements and messages
 * never leave the device until the user saves the rows they picked.
 *
 * Every parser returns rows shaped like:
 *   { ref, date: 'YYYY-MM-DD', party, amount (positive), kind: 'expense' | 'income', raw }
 * `fee` is set when `amount` includes a transaction cost; `bank` marks a bank's own message.
 */
import { daysInMonth, todayISO } from './format'

const pad = (n) => String(n).padStart(2, '0')
const num = (s) => parseFloat(String(s ?? '').replace(/[^\d.-]/g, '')) || 0

/** "Customer Transfer to - 2547****123 JOHN DOE" -> "JOHN DOE" */
export function partyFrom(details) {
    const d = String(details || '').replace(/\s+/g, ' ').trim()
    if (/airtel money/i.test(d)) return 'AIRTEL MONEY'
    // The payee follows the LAST "to -" / "from 123456 -": details can say "to" twice,
    // e.g. "Customer Payment to Small Business to - JANE DOE"
    const marks = [...d.matchAll(/\b(?:to|from|by)\b\s*(?:-|\d[\d*]*\s*-)\s*/gi)]
    const m = marks.length ? null : d.match(/\b(?:to|from)\b\s*-?\s*(?:\d+\s*-\s*)?(.+)$/i)
    let p = marks.length ? d.slice(marks.at(-1).index + marks.at(-1)[0].length) : m ? m[1] : d
    p = p.replace(/\b(acc\.?|account)\b.*$/i, '')
        .replace(/\b\d{2,}\*+\d+\b/g, '')
        .replace(/\b(?:254|0)7\d{8}\b/g, '')
        .replace(/\bvia API\b/gi, '')
        .replace(/^bank\s+\d+\s*-\s*/i, '')          // "Bank 123456 - EQUITY BANK…"
        .replace(/\s*-\s*[\w ]{0,20}\bto customer\s*$/i, '')   // "…- Bank to Customer", "…- B2C to Customer"
        .replace(/\s+/g, ' ')
        .replace(/^[\s\-–:,.]+|[\s\-–:,.]+$/g, '')
    return p || d
}

/**
 * Statements list a transfer's fee as its own row with the same receipt number.
 * Fold each fee into the payment it came with (as the SMS import does), so one
 * receipt is one transaction; any other repeat of a receipt gets a suffix.
 */
/**
 * Fuliza is an overdraft. "OverDraft of Credit Party" is the loan arriving: not income,
 * and what it paid for is already its own row. "OD Loan Repayment" (shown as
 * M-PESA Overdraw) is you paying it back: a debt payment.
 */
export function fulizaType(details) {
    const d = details || ''
    if (/overdraft of credit/i.test(d)) return 'loan'
    if (/\bOD Loan Repayment\b|M-PESA Overdraw|fuliza.*repay/i.test(d)) return 'repay'
    return null
}

function mergeSameReceipt(rows) {
    const isFee = (r) => /charge|fee/i.test(r.raw)
    const main = new Map()
    for (const r of rows) if (!isFee(r) && r.kind === 'expense' && !main.has(r.ref)) main.set(r.ref, r)
    const out = []
    const seen = new Map()
    for (const r of rows) {
        const parent = main.get(r.ref)
        if (isFee(r) && r.kind === 'expense' && parent && parent !== r && parent.kind === 'expense') {
            parent.amount = Math.round((parent.amount + r.amount) * 100) / 100
            parent.fee = Math.round(((parent.fee || 0) + r.amount) * 100) / 100
            continue
        }
        const n = (seen.get(r.ref) || 0) + 1
        seen.set(r.ref, n)
        out.push(n === 1 ? r : { ...r, ref: `${r.ref}-${n}` })
    }
    return out
}

/** Same rule key the backend learns with: upper case, no digits or masks. */
export const normaliseParty = (party) =>
    String(party || '').replace(/[\d*]+/g, ' ').toUpperCase().replace(/\s+/g, ' ').trim()

function hashRef(s) {
    let h = 0
    for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) | 0
    return 'X' + (h >>> 0).toString(36).toUpperCase()
}

function normDate(s) {
    const t = String(s || '').trim()
    let m = t.match(/(\d{4})-(\d{1,2})-(\d{1,2})/)
    if (m) return `${m[1]}-${pad(m[2])}-${pad(m[3])}`
    m = t.match(/(\d{1,2})\/(\d{1,2})\/(\d{2,4})/)
    if (m) {
        const y = m[3].length === 2 ? 2000 + +m[3] : +m[3]
        return `${y}-${pad(m[2])}-${pad(m[1])}`
    }
    return null
}

/**
 * M-Pesa codes start with their date: year (U = 2026), month (A = Jan), day (1-9, then A = 10).
 * Returns null when that isn't a real date up to today.
 */
export function dateFromCode(code) {
    const c = String(code || '').toUpperCase()
    if (!/^[A-Z][A-L][1-9A-V]/.test(c)) return null
    const nth = (ch) => ch.charCodeAt(0) - 64
    const day = /\d/.test(c[2]) ? +c[2] : nth(c[2]) + 9
    const date = `${2005 + nth(c[0])}-${pad(nth(c[1]))}-${pad(day)}`
    return day <= daysInMonth(date.slice(0, 7)) && date <= todayISO() ? date : null
}

/** "Bank to M-PESA transfer of KES 2,900.00 to 2547… - JOHN DOE successfully processed. … M-PESA Ref ID: ULN…" */
const BANK_TRANSFER = /Bank to M-?PESA transfer of (?:KES|Ksh)\s?([\d,]+(?:\.\d+)?) to (\d{9,12})(?:\s*-\s*(.+?))?\s+(?:was |has been )?successfully processed\.?(?:\s*Transaction Ref(?:erence)? ID:?\s*([A-Z0-9]+)\.?)?(?:\s*M-?PESA Ref(?:erence)? ID:?\s*([A-Z0-9]{10})\b\.?)?/gi

/**
 * Pasted messages, one or many: M-Pesa SMS (a 10-character code then "Confirmed")
 * and the bank's own bank to M-PESA transfer messages.
 */
export function parseSms(input) {
    const out = []
    // Bank messages are taken out first, so their words can't be mistaken for part of an M-Pesa one
    const text = String(input).replace(/\s+/g, ' ').replace(BANK_TRANSFER, (raw, amount, phone, name, bankRef, code) => {
        const ref = (code || bankRef || hashRef(raw)).toUpperCase()
        out.push({ ref, date: dateFromCode(code) || todayISO(), party: name?.trim() || phone, amount: num(amount), kind: 'expense', raw: raw.slice(0, 200), bank: true })
        return ' '
    })
    const re = /\b([A-Z0-9]{10})\s+[Cc]onfirmed/g
    const starts = []
    let m
    while ((m = re.exec(text))) starts.push([m.index, m[1]])

    starts.forEach(([index, ref], k) => {
        const seg = text.slice(index, starts[k + 1]?.[0]).replace(/\s+/g, ' ')
        const am = seg.match(/Ksh\s?([\d,]+(?:\.\d+)?)/i)
        if (!am) return
        let amount = num(am[1])

        const dm = seg.match(/\bon (\d{1,2})\/(\d{1,2})\/(\d{2,4})/)
        const date = dm ? normDate(`${dm[1]}/${dm[2]}/${dm[3]}`) : todayISO()

        let kind = 'expense'
        let party = ''
        if (/you have received/i.test(seg)) {
            kind = 'income'
            party = seg.match(/from (.+?)(?: \d{9,12})? on \d/i)?.[1] || 'Received'
        } else if (/paid to/i.test(seg)) {
            party = seg.match(/paid to (.+?)\.? on \d/i)?.[1]
        } else if (/sent to/i.test(seg)) {
            party = seg.match(/sent to (.+?)(?: for account.*?| \d{9,12})?\.? on \d/i)?.[1]
        } else if (/withdraw/i.test(seg)) {
            party = 'Cash withdrawal'
        } else if (/airtime/i.test(seg)) {
            party = 'Airtime'
        } else if (/transferred to/i.test(seg)) {
            party = seg.match(/transferred to (.+?)(?: account)?\.? on/i)?.[1] || 'Transfer'
        } else if (/give ksh/i.test(seg)) {
            kind = 'income'
            party = 'Cash deposit'
        }

        // The fee is real spending: fold it into the payment it came with
        const fee = seg.match(/Transaction cost,?\s*Ksh\s?([\d,]+\.\d+)/i)
        const cost = kind === 'expense' && fee ? num(fee[1]) : 0
        amount += cost

        out.push({ ref, date, party: (party || 'M-Pesa').trim(), amount: Math.round(amount * 100) / 100, kind, raw: seg.slice(0, 200), ...(cost && { fee: cost }) })
    })
    return out
}

/**
 * Text of an M-Pesa statement (from the PDF, or copied out of it):
 * Receipt No. | Completion Time | Details | Status | Paid In | Withdrawn | Balance
 * Withdrawals print as negative numbers; failed rows are skipped.
 */
export function parseStatementText(text) {
    const flat = String(text).replace(/\s+/g, ' ')
    const re = /\b([A-Z0-9]{10})\s+(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}(?::\d{2})?\s+(.+?)\s+(Completed|Failed|COMPLETED|FAILED)\s+(-?[\d,]+\.\d{2})\s+(-?[\d,]+\.\d{2})?/g
    const out = []
    let m
    while ((m = re.exec(flat))) {
        if (/fail/i.test(m[4])) continue
        const amount = num(m[5])
        if (!amount) continue
        out.push({
            ref: m[1], date: m[2], party: partyFrom(m[3]),
            amount: Math.abs(amount), kind: amount < 0 ? 'expense' : 'income', raw: m[3].slice(0, 200),
        })
    }
    return markFuliza(mergeSameReceipt(out))
}

function markFuliza(rows) {
    return rows.map((r) => {
        const fuliza = fulizaType(`${r.raw} ${r.party}`)
        return fuliza ? { ...r, fuliza } : r
    })
}

function csvRows(text) {
    const rows = []
    let row = [], field = '', quoted = false
    for (let i = 0; i < text.length; i++) {
        const ch = text[i]
        if (quoted) {
            if (ch === '"') {
                if (text[i + 1] === '"') { field += '"'; i++ } else quoted = false
            } else field += ch
        } else if (ch === '"') quoted = true
        else if (ch === ',') { row.push(field); field = '' }
        else if (ch === '\n') { row.push(field); rows.push(row); row = []; field = '' }
        else if (ch !== '\r') field += ch
    }
    if (field || row.length) { row.push(field); rows.push(row) }
    return rows
}

/** A CSV export of a statement. Finds its columns by their headers. */
export function parseCsv(text) {
    const rows = csvRows(text)
    const hi = rows.findIndex((r) => r.some((c) => /receipt|completion|paid in|withdrawn|^\s*date\s*$/i.test(c)))
    if (hi < 0) return parseStatementText(text)

    const head = rows[hi].map((c) => c.trim().toLowerCase())
    const col = (...keys) => head.findIndex((c) => keys.some((k) => c.includes(k)))
    const iRef = col('receipt'), iTime = col('completion', 'date'), iDet = col('details', 'description', 'narration')
    const iStatus = col('status'), iIn = col('paid in', 'credit'), iOut = col('withdrawn', 'debit'), iAmt = col('amount')

    return mergeSameReceipt(rows.slice(hi + 1).map((r) => {
        if (iStatus >= 0 && /fail/i.test(r[iStatus] || '')) return null
        const amount = iAmt >= 0 ? num(r[iAmt]) : num(r[iIn]) - Math.abs(num(r[iOut]))
        const date = normDate(r[iTime])
        if (!amount || !date) return null
        const details = r[iDet] || ''
        return {
            ref: (iRef >= 0 && r[iRef]?.trim()) || hashRef(date + details + amount),
            date, party: partyFrom(details), amount: Math.abs(amount),
            kind: amount < 0 ? 'expense' : 'income', raw: details.slice(0, 200),
        }
    }).filter(Boolean)).map((r) => {
        const fuliza = fulizaType(`${r.raw} ${r.party}`)
        return fuliza ? { ...r, fuliza } : r
    })
}

/**
 * Built-in guesses for common Kenyan payees. Each points at a category or pot
 * by name, since ids differ per user. First match wins (so "UBER EATS" beats "UBER").
 */
const KEYWORDS = [
    // Subscriptions go to a fixed cost of the same name when you have one (checked before Uber Eats / Uber)
    ['NETFLIX', { cat: /netflix/i }], ['UBER ONE', { cat: /uber one|uber eats sub/i }],
    // Payments to KCB go to a KCB debt when you track one
    ['KCB', { pot: /kcb/i }],
    ['UBER EATS', { cat: /eat/i }], ['GLOVO', { cat: /eat/i }], ['JUMIA FOOD', { cat: /eat/i }],
    ['KFC', { cat: /eat/i }], ['JAVA', { cat: /eat/i }], ['ARTCAFFE', { cat: /eat/i }],
    ['CHICKEN INN', { cat: /eat/i }], ['PIZZA', { cat: /eat/i }], ['KENCHIC', { cat: /eat/i }],
    ['CAFE', { cat: /eat/i }], ['RESTAURANT', { cat: /eat/i }],
    ['BOLT', { cat: /bolt|taxi/i }], ['UBER', { cat: /bolt|taxi/i }], ['FARAS', { cat: /bolt|taxi/i }],
    ['NAIVAS', { cat: /grocer/i }], ['QUICKMART', { cat: /grocer/i }], ['QUICK MART', { cat: /grocer/i }],
    ['CARREFOUR', { cat: /grocer/i }], ['CHANDARANA', { cat: /grocer/i }], ['MAGUNAS', { cat: /grocer/i }],
    ['GREENSPOON', { cat: /grocer/i }],
    ['AIRTIME', { cat: /airtime|data/i }], ['BUNDLE', { cat: /airtime|data/i }],
    ['KPLC', { cat: /electric/i }], ['ZUKU', { cat: /wi-?fi|internet/i }], ['SAFARICOM HOME', { cat: /wi-?fi|internet/i }],
    ['FAIBA', { cat: /wi-?fi|internet/i }], ['NAIROBI WATER', { cat: /water/i }],
    ['JUMIA', { cat: /shop/i }], ['KILIMALL', { cat: /shop/i }], ['SHEIN', { cat: /shop/i }],
    ['CHARGE', { cat: /other|charge/i }],
    ['M-SHWARI', { pot: /emergency/i }], ['MSHWARI', { pot: /emergency/i }], ['LOCK SAVINGS', { pot: /emergency/i }],
    ['KCB M-PESA', { pot: /emergency/i }],
]

/**
 * Best target for an imported row: 'c:<category id>', 'p:<pot id>', 'income' or '' (needs a category).
 * Learned rules (from earlier imports) come first, then income, then the keyword list.
 */
export function suggestTarget(row, { categories, pots, rules }) {
    const learned = rules.find((r) => r.pattern === normaliseParty(row.party))
    if (learned) return learned.target
    if (row.kind === 'income') return 'income'

    const text = `${row.party} ${row.raw || ''}`.toUpperCase()
    for (const [word, to] of KEYWORDS) {
        if (!text.includes(word)) continue
        if (to.cat) {
            const c = categories.find((x) => to.cat.test(x.name))
            if (c) return `c:${c.id}`
        }
        if (to.pot) {
            const p = pots.find((x) => to.pot.test(x.name))
            if (p) return `p:${p.id}`
        }
    }
    return ''
}
