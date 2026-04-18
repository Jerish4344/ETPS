/**
 * API module — centralizes all backend communication.
 * Supports JWT authentication with automatic token refresh.
 */
const API = (() => {
    const BASE_URL = 'http://127.0.0.1:8000/api';
    let mode = 'api'; // 'api' or 'csv'
    let csvData = null;
    let isRefreshing = false;
    let refreshPromise = null;

    /** Get stored access token */
    function getAccessToken() {
        return sessionStorage.getItem('etps_access_token');
    }

    /** Get stored refresh token */
    function getRefreshToken() {
        return sessionStorage.getItem('etps_refresh_token');
    }

    /** Store JWT tokens */
    function storeTokens(tokens) {
        if (tokens.access) sessionStorage.setItem('etps_access_token', tokens.access);
        if (tokens.refresh) sessionStorage.setItem('etps_refresh_token', tokens.refresh);
    }

    /** Clear all auth data */
    function clearAuth() {
        sessionStorage.removeItem('etps_access_token');
        sessionStorage.removeItem('etps_refresh_token');
        sessionStorage.removeItem('etps_user');
    }

    /** Refresh the access token using the refresh token */
    async function refreshAccessToken() {
        const refresh = getRefreshToken();
        if (!refresh) throw new Error('No refresh token');

        const res = await fetch(`${BASE_URL}/token/refresh/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh }),
        });

        if (!res.ok) {
            clearAuth();
            throw new Error('Session expired. Please login again.');
        }

        const data = await res.json();
        storeTokens(data);
        return data.access;
    }

    /**
     * Generic fetch wrapper with JWT auth and auto-refresh on 401.
     */
    async function request(endpoint, options = {}, skipAuth = false) {
        const url = `${BASE_URL}${endpoint}`;
        const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };

        // Add Authorization header if we have a token
        if (!skipAuth) {
            const token = getAccessToken();
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }
        }

        const config = { ...options, headers };

        try {
            let res = await fetch(url, config);

            // If 401, try refreshing the token once
            if (res.status === 401 && !skipAuth && getRefreshToken()) {
                if (!isRefreshing) {
                    isRefreshing = true;
                    refreshPromise = refreshAccessToken().finally(() => {
                        isRefreshing = false;
                    });
                }

                try {
                    const newToken = await refreshPromise;
                    headers['Authorization'] = `Bearer ${newToken}`;
                    res = await fetch(url, { ...options, headers });
                } catch {
                    // Refresh failed — redirect to login
                    clearAuth();
                    window.location.href = '/etps/';
                    throw new Error('Session expired');
                }
            }

            if (!res.ok) {
                // 403 = not authorized for this role
                if (res.status === 403) {
                    const errBody = await res.json().catch(() => ({}));
                    throw new Error(errBody.detail || 'Access denied. Insufficient permissions.');
                }
                const errorBody = await res.json().catch(() => ({}));
                throw new Error(
                    errorBody.detail || `HTTP ${res.status}: ${res.statusText}`
                );
            }
            // CSV export returns blob
            if (res.headers.get('Content-Type')?.includes('text/csv')) {
                return res.blob();
            }
            return res.json();
        } catch (err) {
            if (err.name === 'TypeError' && err.message.includes('fetch')) {
                console.warn('API unreachable, switching to CSV mode if available');
                if (csvData) {
                    mode = 'csv';
                    return csvData;
                }
            }
            throw err;
        }
    }

    return {
        /** Set data source mode */
        setMode(m) { mode = m; },
        getMode() { return mode; },

        /**
         * POST /api/login/ — authenticate via StyleHR, receive JWT tokens.
         * Stores tokens + employee data in sessionStorage.
         */
        async login(email, password) {
            const data = await request('/login/', {
                method: 'POST',
                body: JSON.stringify({ email, password }),
            }, true); // skipAuth for login

            // Store JWT tokens
            if (data.tokens) {
                storeTokens(data.tokens);
            }
            // Store employee data for UI use
            if (data.employee) {
                sessionStorage.setItem('etps_user', JSON.stringify(data.employee));
            }
            // Store StyleHR profile for form auto-fill
            if (data.stylehr_profile) {
                sessionStorage.setItem('etps_stylehr_profile', JSON.stringify(data.stylehr_profile));
            }
            return data;
        },

        /** Get the currently logged-in employee data, or null */
        getLoggedInUser() {
            try {
                const raw = sessionStorage.getItem('etps_user');
                return raw ? JSON.parse(raw) : null;
            } catch { return null; }
        },

        /** Get the StyleHR profile data stored at login */
        getStyleHRProfile() {
            try {
                const raw = sessionStorage.getItem('etps_stylehr_profile');
                return raw ? JSON.parse(raw) : null;
            } catch { return null; }
        },

        /** Get the user's role ('admin' or 'employee') */
        getRole() {
            const user = this.getLoggedInUser();
            return user?.role || 'employee';
        },

        /** Check if user is authenticated (has tokens) */
        isAuthenticated() {
            return !!getAccessToken();
        },

        /** Clear login session and tokens */
        logout() {
            clearAuth();
            sessionStorage.removeItem('etps_stylehr_profile');
        },

        /** Load CSV fallback data from a URL or file content */
        async loadCSV(urlOrText) {
            let text;
            if (urlOrText.startsWith('http')) {
                const res = await fetch(urlOrText);
                text = await res.text();
            } else {
                text = urlOrText;
            }
            csvData = parseCSV(text);
            mode = 'csv';
            return csvData;
        },

        /** POST /api/submit/ */
        submitForm(payload) {
            return request('/submit/', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
        },

        /** GET /api/my-submissions/ */
        getMySubmissions(params = {}) {
            const qs = new URLSearchParams(params).toString();
            return request(`/my-submissions/${qs ? '?' + qs : ''}`);
        },

        /** GET /api/dashboard/summary/ */
        getSummary() {
            return request('/dashboard/summary/');
        },

        /** GET /api/dashboard/departments/ */
        getDepartments() {
            return request('/dashboard/departments/');
        },

        /** GET /api/dashboard/challenges/ */
        getChallenges() {
            return request('/dashboard/challenges/');
        },

        /** GET /api/dashboard/themes/ */
        getThemes() {
            return request('/dashboard/themes/');
        },

        /** GET /api/dashboard/tracker/ */
        getTracker(params = {}) {
            const qs = new URLSearchParams(params).toString();
            return request(`/dashboard/tracker/${qs ? '?' + qs : ''}`);
        },

        /** GET /api/submissions/ */
        getSubmissions(params = {}) {
            const qs = new URLSearchParams(params).toString();
            return request(`/submissions/${qs ? '?' + qs : ''}`);
        },

        /** GET /api/actions/ */
        getActions() {
            return request('/actions/');
        },

        /** POST /api/actions/ */
        createAction(payload) {
            return request('/actions/', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
        },

        /** PATCH /api/actions/:id/ */
        updateAction(id, payload) {
            return request(`/actions/${id}/`, {
                method: 'PATCH',
                body: JSON.stringify(payload),
            });
        },

        /** GET /api/export/submissions/ → triggers CSV download */
        async exportCSV() {
            const blob = await request('/export/submissions/');
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'etps_submissions.csv';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        },
    };
})();


/**
 * Minimal CSV parser (handles quoted fields).
 */
function parseCSV(text) {
    const lines = text.trim().split('\n');
    if (lines.length < 2) return [];
    const headers = lines[0].split(',').map(h => h.trim().replace(/^"|"$/g, ''));
    return lines.slice(1).map(line => {
        const values = line.split(',').map(v => v.trim().replace(/^"|"$/g, ''));
        const row = {};
        headers.forEach((h, i) => { row[h] = values[i] || ''; });
        return row;
    });
}


/**
 * Toast notification helper.
 */
function showToast(message, type = 'success', duration = 4000) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="flex items-center gap-3">
            <span class="text-lg">${type === 'success' ? '✓' : type === 'error' ? '✕' : 'ℹ'}</span>
            <span class="font-medium">${message}</span>
        </div>
    `;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), duration);
}
