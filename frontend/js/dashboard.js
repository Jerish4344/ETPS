/**
 * Dashboard logic — fetches data, renders charts and tables.
 * Uses Chart.js for visualizations. Admin only.
 */
document.addEventListener('DOMContentLoaded', () => {
    // ── Auth guard (admin only) ────────────────────────────────────────
    if (!API.isAuthenticated()) {
        window.location.href = API.pageUrl('login.html');
        return;
    }
    if (API.getRole() !== 'admin') {
        window.location.href = API.pageUrl('index.html');
        return;
    }

    // State
    let summaryData = {};
    let departmentData = [];
    let themesData = [];
    let trackerData = [];

    // DOM references
    const totalEmployeesEl  = document.getElementById('totalEmployees');
    const submittedPctEl    = document.getElementById('submittedPct');
    const pendingPctEl      = document.getElementById('pendingPct');
    const reviewedCountEl   = document.getElementById('reviewedCount');
    const deptTableBody     = document.getElementById('deptTableBody');
    const trackerTableBody  = document.getElementById('trackerTableBody');
    const searchInput       = document.getElementById('searchInput');
    const deptFilter        = document.getElementById('deptFilter');
    const exportBtn         = document.getElementById('exportBtn');
    const csvUpload         = document.getElementById('csvUpload');
    const dataSourceToggle  = document.getElementById('dataSourceToggle');
    const refreshBtn        = document.getElementById('refreshBtn');

    let themeChart = null;
    let deptChart = null;

    // ── Data fetching ──────────────────────────────────────────────────

    async function loadAll() {
        showLoading(true);
        try {
            const [summary, departments, themes, tracker] = await Promise.all([
                API.getSummary(),
                API.getDepartments(),
                API.getThemes(),
                API.getTracker(),
            ]);

            summaryData = summary;
            departmentData = departments;
            themesData = themes;
            trackerData = tracker;

            renderSummaryCards();
            renderDeptTable();
            renderThemeChart();
            renderDeptChart();
            renderTracker();
            populateDeptFilter();
        } catch (err) {
            console.error('Failed to load dashboard data:', err);
            showToast('Failed to load dashboard data. Check if the backend is running.', 'error');
        } finally {
            showLoading(false);
        }
    }

    function showLoading(show) {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) overlay.classList.toggle('hidden', !show);
    }

    // ── Summary cards ──────────────────────────────────────────────────

    function renderSummaryCards() {
        animateValue(totalEmployeesEl, 0, summaryData.total_employees, 600);
        animateValue(submittedPctEl, 0, summaryData.submitted_pct, 600, '%');
        animateValue(pendingPctEl, 0, summaryData.pending_pct, 600, '%');
        animateValue(reviewedCountEl, 0, summaryData.reviewed_submissions, 600);
    }

    function animateValue(el, start, end, duration, suffix = '') {
        const startTime = performance.now();
        const numEnd = parseFloat(end) || 0;
        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
            const current = Math.round((start + (numEnd - start) * eased) * 10) / 10;
            el.textContent = (Number.isInteger(numEnd) ? Math.round(current) : current.toFixed(1)) + suffix;
            if (progress < 1) requestAnimationFrame(update);
        }
        requestAnimationFrame(update);
    }

    // ── Department table ───────────────────────────────────────────────

    function renderDeptTable() {
        deptTableBody.innerHTML = departmentData.map(d => {
            const riskClass = d.submission_rate < 50 ? 'risk-high' :
                              d.submission_rate < 75 ? 'risk-medium' : 'risk-low';
            const badge = d.submission_rate < 50
                ? '<span class="badge badge-danger ml-2">High Risk</span>'
                : d.submission_rate < 75
                ? '<span class="badge badge-warning ml-2">At Risk</span>'
                : '<span class="badge badge-success ml-2">On Track</span>';

            return `
                <tr class="${riskClass} hover:bg-blue-50/50 transition-colors">
                    <td class="px-6 py-4 font-medium text-gray-900">${escapeHTML(d.department)}${badge}</td>
                    <td class="px-6 py-4 text-center text-gray-600">${d.total_employees}</td>
                    <td class="px-6 py-4 text-center">
                        <span class="text-green-700 font-semibold">${d.submitted}</span>
                    </td>
                    <td class="px-6 py-4 text-center">
                        <span class="${d.pending > 0 ? 'text-red-600 font-semibold' : 'text-gray-400'}">${d.pending}</span>
                    </td>
                    <td class="px-6 py-4">
                        <div class="flex items-center gap-3">
                            <div class="flex-1 bg-gray-200 rounded-full h-2.5">
                                <div class="h-2.5 rounded-full transition-all duration-500 ${
                                    d.submission_rate >= 75 ? 'bg-green-500' :
                                    d.submission_rate >= 50 ? 'bg-amber-500' : 'bg-red-500'
                                }" style="width: ${d.submission_rate}%"></div>
                            </div>
                            <span class="text-sm font-bold w-14 text-right ${
                                d.submission_rate >= 75 ? 'text-green-700' :
                                d.submission_rate >= 50 ? 'text-amber-700' : 'text-red-700'
                            }">${d.submission_rate}%</span>
                        </div>
                    </td>
                </tr>
            `;
        }).join('');
    }

    // ── Theme chart (bar) ──────────────────────────────────────────────

    function renderThemeChart() {
        const ctx = document.getElementById('themeChart')?.getContext('2d');
        if (!ctx || themesData.length === 0) return;

        const colors = [
            '#3b82f6', '#ef4444', '#f59e0b', '#10b981', '#8b5cf6',
            '#ec4899', '#06b6d4', '#84cc16',
        ];

        if (themeChart) themeChart.destroy();
        themeChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: themesData.map(t => t.name),
                datasets: [{
                    label: 'Challenges',
                    data: themesData.map(t => t.challenge_count),
                    backgroundColor: themesData.map((_, i) => colors[i % colors.length]),
                    borderRadius: 6,
                    borderSkipped: false,
                    barPercentage: 0.6,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#1e293b',
                        titleFont: { size: 13, weight: '600' },
                        bodyFont: { size: 12 },
                        padding: 12,
                        cornerRadius: 8,
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { precision: 0, font: { size: 12 } },
                        grid: { color: '#f1f5f9' },
                    },
                    x: {
                        ticks: { font: { size: 11 } },
                        grid: { display: false },
                    },
                },
            },
        });
    }

    // ── Department donut chart ─────────────────────────────────────────

    function renderDeptChart() {
        const ctx = document.getElementById('deptChart')?.getContext('2d');
        if (!ctx || departmentData.length === 0) return;

        const colors = [
            '#3b82f6', '#ef4444', '#f59e0b', '#10b981', '#8b5cf6',
            '#ec4899', '#06b6d4', '#84cc16', '#f97316', '#6366f1',
            '#14b8a6', '#e11d48', '#a855f7', '#0ea5e9',
        ];

        if (deptChart) deptChart.destroy();
        deptChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: departmentData.map(d => d.department),
                datasets: [{
                    data: departmentData.map(d => d.total_employees),
                    backgroundColor: departmentData.map((_, i) => colors[i % colors.length]),
                    borderWidth: 2,
                    borderColor: '#ffffff',
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            padding: 12,
                            usePointStyle: true,
                            pointStyleWidth: 10,
                            font: { size: 11 },
                        },
                    },
                    tooltip: {
                        backgroundColor: '#1e293b',
                        padding: 12,
                        cornerRadius: 8,
                    },
                },
                cutout: '55%',
            },
        });
    }

    // ── Submission tracker table ───────────────────────────────────────

    function renderTracker(data) {
        const list = data || trackerData;
        trackerTableBody.innerHTML = list.map(emp => {
            const statusBadge = emp.has_submitted
                ? `<span class="badge badge-success">Submitted</span>`
                : `<span class="badge badge-danger pulse-dot">Not Submitted</span>`;
            const date = emp.latest_submission_date
                ? new Date(emp.latest_submission_date).toLocaleDateString('en-IN', {
                    day: '2-digit', month: 'short', year: 'numeric'
                })
                : '—';

            return `
                <tr class="hover:bg-blue-50/50 transition-colors border-b border-gray-100">
                    <td class="px-5 py-3 font-mono text-sm text-gray-500">${escapeHTML(emp.emp_id)}</td>
                    <td class="px-5 py-3 font-medium text-gray-900">${escapeHTML(emp.name)}</td>
                    <td class="px-5 py-3 text-gray-600">${escapeHTML(emp.department)}</td>
                    <td class="px-5 py-3 text-gray-600">${escapeHTML(emp.designation)}</td>
                    <td class="px-5 py-3 text-center">${statusBadge}</td>
                    <td class="px-5 py-3 text-gray-500 text-sm">${date}</td>
                </tr>
            `;
        }).join('');
    }

    // ── Filters ────────────────────────────────────────────────────────

    function populateDeptFilter() {
        const departments = [...new Set(trackerData.map(e => e.department))].sort();
        deptFilter.innerHTML = '<option value="">All Departments</option>' +
            departments.map(d => `<option value="${escapeHTML(d)}">${escapeHTML(d)}</option>`).join('');
    }

    function applyFilters() {
        const search = searchInput.value.trim().toLowerCase();
        const dept = deptFilter.value;

        let filtered = trackerData;
        if (dept) {
            filtered = filtered.filter(e => e.department === dept);
        }
        if (search) {
            filtered = filtered.filter(e =>
                e.name.toLowerCase().includes(search) ||
                e.emp_id.toLowerCase().includes(search) ||
                e.department.toLowerCase().includes(search)
            );
        }
        renderTracker(filtered);
    }

    if (searchInput) {
        let debounceTimer;
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(applyFilters, 300);
        });
    }
    if (deptFilter) deptFilter.addEventListener('change', applyFilters);

    // ── Export ──────────────────────────────────────────────────────────

    if (exportBtn) {
        exportBtn.addEventListener('click', async () => {
            try {
                await API.exportCSV();
                showToast('CSV export downloaded!', 'success');
            } catch (err) {
                showToast('Export failed: ' + err.message, 'error');
            }
        });
    }

    // ── CSV fallback upload ────────────────────────────────────────────

    if (csvUpload) {
        csvUpload.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = async (ev) => {
                try {
                    await API.loadCSV(ev.target.result);
                    showToast('CSV data loaded. Dashboard is in offline mode.', 'info');
                    loadAll();
                } catch (err) {
                    showToast('Failed to parse CSV: ' + err.message, 'error');
                }
            };
            reader.readAsText(file);
        });
    }

    // ── Google Sheet CSV import ────────────────────────────────────────

    if (dataSourceToggle) {
        dataSourceToggle.addEventListener('click', () => {
            const url = prompt(
                'Enter the published Google Sheet CSV URL:\n' +
                '(File → Share → Publish to web → CSV format)'
            );
            if (url && url.startsWith('https://')) {
                API.loadCSV(url).then(() => {
                    showToast('Google Sheet data loaded!', 'success');
                    loadAll();
                }).catch(err => {
                    showToast('Failed to load sheet: ' + err.message, 'error');
                });
            }
        });
    }

    // ── Refresh ────────────────────────────────────────────────────────

    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => loadAll());
    }

    // ── Utils ──────────────────────────────────────────────────────────

    function escapeHTML(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    // ── Init ───────────────────────────────────────────────────────────
    loadAll();
});
