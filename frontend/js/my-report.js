/**
 * My Report page — displays the logged-in employee's own submissions.
 */
document.addEventListener('DOMContentLoaded', async () => {
    // Auth guard
    if (!API.isAuthenticated()) {
        window.location.href = '/etps/login.html';
        return;
    }

    const user = API.getLoggedInUser();
    const userNameEl = document.getElementById('userName');
    const loadingEl = document.getElementById('loading');
    const emptyEl = document.getElementById('emptyState');
    const listEl = document.getElementById('submissionsList');
    const logoutBtn = document.getElementById('logoutBtn');

    if (user && userNameEl) {
        userNameEl.textContent = user.name || user.emp_id || '';
    }

    logoutBtn.addEventListener('click', () => {
        API.logout();
        window.location.href = '/etps/login.html';
    });

    try {
        const data = await API.getMySubmissions();
        const submissions = data.results || data || [];

        loadingEl.classList.add('hidden');

        if (!submissions.length) {
            emptyEl.classList.remove('hidden');
            return;
        }

        listEl.classList.remove('hidden');

        submissions.forEach(sub => {
            const statusColor = sub.status === 'reviewed'
                ? 'bg-green-100 text-green-700'
                : sub.status === 'pending'
                ? 'bg-yellow-100 text-yellow-700'
                : 'bg-gray-100 text-gray-700';

            const date = sub.submitted_at
                ? new Date(sub.submitted_at).toLocaleDateString('en-IN', {
                    day: 'numeric', month: 'short', year: 'numeric',
                    hour: '2-digit', minute: '2-digit',
                })
                : '';

            const card = document.createElement('div');
            card.className = 'bg-white rounded-xl border border-gray-200 p-6 shadow-sm hover:shadow-md transition-shadow';
            card.innerHTML = `
                <div class="flex items-center justify-between mb-3">
                    <div class="flex items-center gap-3">
                        <span class="text-sm font-semibold text-gray-900">Submission #${sub.id}</span>
                        <span class="px-2.5 py-0.5 rounded-full text-xs font-medium ${statusColor}">${sub.status}</span>
                    </div>
                    <span class="text-xs text-gray-400">${date}</span>
                </div>
                <div class="flex gap-6 text-sm text-gray-600">
                    <div>
                        <span class="text-gray-400">Tasks:</span>
                        <span class="font-medium text-gray-900">${sub.task_count ?? 0}</span>
                    </div>
                    <div>
                        <span class="text-gray-400">Challenges:</span>
                        <span class="font-medium text-gray-900">${sub.challenge_count ?? 0}</span>
                    </div>
                    <div>
                        <span class="text-gray-400">Department:</span>
                        <span class="font-medium text-gray-900">${sub.department || '-'}</span>
                    </div>
                </div>
            `;
            listEl.appendChild(card);
        });
    } catch (err) {
        loadingEl.classList.add('hidden');
        console.error('Failed to load submissions:', err);
        listEl.classList.remove('hidden');
        listEl.innerHTML = `
            <div class="text-center py-12">
                <p class="text-red-500 font-medium">Failed to load submissions</p>
                <p class="text-gray-400 text-sm mt-1">${err.message}</p>
            </div>
        `;
    }
});
