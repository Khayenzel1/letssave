/**
 * Read the text out of an M-Pesa statement PDF in the browser.
 * Safaricom statements are password protected (usually your ID number);
 * the password is only used here and is never sent anywhere.
 */
import * as pdfjs from 'pdfjs-dist'
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl

export class PdfPasswordError extends Error {}

export async function pdfText(file, password) {
    const data = new Uint8Array(await file.arrayBuffer())
    let doc
    try {
        doc = await pdfjs.getDocument({ data, password: password || undefined }).promise
    } catch (e) {
        if (e?.name === 'PasswordException') {
            throw new PdfPasswordError(password ? 'That password is wrong.' : 'This statement needs its password.')
        }
        throw e
    }
    const pages = []
    for (let i = 1; i <= doc.numPages; i++) {
        const page = await doc.getPage(i)
        const content = await page.getTextContent()
        pages.push(content.items.map((it) => it.str).join(' '))
    }
    await doc.destroy()
    return pages.join('\n')
}
