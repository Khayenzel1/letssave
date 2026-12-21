/**
 * Turn an axios failure into something a user can act on.
 *
 * The API is on Render's free tier and sleeps after ~15 minutes idle, so the
 * most common "error" is a cold start. Say so instead of "Network Error".
 */
export function describeApiError(err) {
    if (err?.code === 'ECONNABORTED' || /timeout/i.test(err?.message ?? '')) {
        return 'The server took too long to respond. It may be waking up — try again in a moment.'
    }
    if (!err?.response) {
        return 'Could not reach the server. Check your connection, then try again.'
    }

    const { status, data } = err.response
    const detail = data?.error || data?.message

    switch (status) {
        case 400: return detail || 'The server rejected that request.'
        // The login form shows the server's own "Incorrect email or password"; elsewhere it's a lost session
        case 401: return detail && detail !== 'Unauthorized' && detail !== 'User not found'
            ? detail : 'You were signed out. Sign in again; nothing you saved is lost.'
        case 404: return detail || 'That no longer exists.'
        case 409: return detail || 'That conflicts with something that already exists.'
        case 429: return detail || 'Too many requests. Wait a minute and try again.'
        case 503: return detail || 'The server is not ready yet. Try again shortly.'
        default:
            if (status >= 500) return detail || 'The server hit an error handling that request.'
            return detail || `Request failed (${status}).`
    }
}

/** True when a "Try again" button makes sense. */
export function isRetryable(err) {
    if (err?.code === 'ECONNABORTED') return true
    if (!err?.response) return true
    return err.response.status >= 500
}
