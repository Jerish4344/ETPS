/**
 * Submission form logic — dynamic rows, validation, submission,
 * and auto-fill from StyleHR login data.
 */
document.addEventListener('DOMContentLoaded', () => {
    // ── Auth guard ─────────────────────────────────────────────────────
    if (!API.isAuthenticated()) {
        window.location.href = '/etps/login.html';
        return;
    }

    const form = document.getElementById('submissionForm');
    const tasksContainer = document.getElementById('tasksContainer');
    const challengesContainer = document.getElementById('challengesContainer');
    const addTaskBtn = document.getElementById('addTaskBtn');
    const addChallengeBtn = document.getElementById('addChallengeBtn');
    const submitBtn = document.getElementById('submitBtn');

    let taskIndex = 1;
    let challengeIndex = 1;

    // ── Auto-fill from login session ───────────────────────────────────

    const loggedInUser = API.getStyleHRProfile() || API.getLoggedInUser();
    const userBadge = document.getElementById('userBadge');
    const userBadgeName = document.getElementById('userBadgeName');
    const logoutBtn = document.getElementById('logoutBtn');

    if (loggedInUser) {
        // Show user badge in header
        const displayName = loggedInUser.username || loggedInUser.name || loggedInUser.employee_name || loggedInUser.full_name || '';
        if (userBadge && displayName) {
            userBadgeName.textContent = displayName;
            userBadge.classList.remove('hidden');
            userBadge.classList.add('flex');
        }
        if (logoutBtn) {
            logoutBtn.classList.remove('hidden');
            logoutBtn.classList.add('inline-flex');
        }

        // Build Employee ID from StyleHR: "{firm.abbreviation}-{employee_code}" e.g. "RR-8437"
        let empId = '';
        const firmAbbr = loggedInUser.store?.firm?.abbreviation || '';
        const empCode = loggedInUser.employee_code || '';
        if (firmAbbr && empCode) {
            empId = `${firmAbbr}-${empCode}`;
        } else {
            empId = loggedInUser.emp_id || loggedInUser.employee_code || loggedInUser.id || '';
        }

        // Map StyleHR fields → form fields.
        const fieldMap = {
            emp_id:      empId,
            emp_name:    loggedInUser.username || loggedInUser.name || loggedInUser.employee_name || loggedInUser.full_name || '',
            designation: loggedInUser.designation || loggedInUser.role || loggedInUser.position || loggedInUser.title || '',
            reports_to:  loggedInUser.reports_to || loggedInUser.reporting_to || loggedInUser.manager || loggedInUser.reporting_manager || '',
            functions:   loggedInUser.functions || loggedInUser.function_name || loggedInUser.job_function || '',
        };

        // Populate and make auto-filled fields read-only
        Object.entries(fieldMap).forEach(([fieldName, value]) => {
            const el = form.elements[fieldName];
            if (!el || !value) return;

            if (el.tagName === 'SELECT') {
                // Try to match an option; if not found, add one
                const optMatch = Array.from(el.options).find(
                    o => o.value.toLowerCase() === String(value).toLowerCase()
                );
                if (optMatch) {
                    el.value = optMatch.value;
                } else {
                    const newOpt = document.createElement('option');
                    newOpt.value = value;
                    newOpt.textContent = value;
                    el.appendChild(newOpt);
                    el.value = value;
                }
                el.classList.add('bg-blue-50', 'cursor-not-allowed');
                el.setAttribute('disabled', 'true');
                // Add hidden input so disabled select still submits
                const hidden = document.createElement('input');
                hidden.type = 'hidden';
                hidden.name = fieldName;
                hidden.value = value;
                el.parentNode.appendChild(hidden);
            } else {
                el.value = value;
                el.readOnly = true;
                el.classList.add('bg-blue-50', 'cursor-not-allowed');
            }
        });
    }

    // Logout handler
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            API.logout();
            window.location.href = '/etps/login.html';
        });
    }

    // Show role-appropriate navigation links
    const dashboardLink = document.getElementById('dashboardLink');
    const myReportLink = document.getElementById('myReportLink');
    if (API.getRole() === 'admin' && dashboardLink) {
        dashboardLink.classList.remove('hidden');
        dashboardLink.classList.add('inline-flex');
    }
    if (myReportLink) {
        myReportLink.classList.remove('hidden');
        myReportLink.classList.add('inline-flex');
    }

    // ── Dynamic row management ─────────────────────────────────────────

    function createTaskRow(index) {
        const row = document.createElement('div');
        row.className = 'task-row row-enter flex gap-3 items-start mb-3';
        row.dataset.index = index;
        row.innerHTML = `
            <span class="flex-shrink-0 w-8 h-10 flex items-center justify-center rounded-lg bg-blue-100 text-blue-700 font-bold text-sm mt-1">${index}</span>
            <div class="flex-1">
                <textarea name="task_desc_${index}" rows="2" required
                    class="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 resize-none"
                    placeholder="Describe what you did..."></textarea>
            </div>
            <select name="task_priority_${index}" class="flex-shrink-0 w-28 px-3 py-2.5 border border-gray-300 rounded-lg text-sm bg-white mt-1">
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="low">Low</option>
            </select>
            <button type="button" class="remove-task flex-shrink-0 w-10 h-10 flex items-center justify-center rounded-lg text-red-500 hover:bg-red-50 hover:text-red-700 mt-1 ${index === 1 ? 'invisible' : ''}" title="Remove task">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </button>
        `;
        return row;
    }

    function createChallengeRow(index) {
        const row = document.createElement('div');
        row.className = 'challenge-row row-enter flex gap-3 items-start mb-3';
        row.dataset.index = index;
        row.innerHTML = `
            <span class="flex-shrink-0 w-8 h-10 flex items-center justify-center rounded-lg bg-amber-100 text-amber-700 font-bold text-sm mt-1">${index}</span>
            <div class="flex-1">
                <textarea name="challenge_desc_${index}" rows="2" required
                    class="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 resize-none"
                    placeholder="Describe the challenge or problem you face..."></textarea>
            </div>
            <button type="button" class="remove-challenge flex-shrink-0 w-10 h-10 flex items-center justify-center rounded-lg text-red-500 hover:bg-red-50 hover:text-red-700 mt-1 ${index === 1 ? 'invisible' : ''}" title="Remove challenge">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </button>
        `;
        return row;
    }

    addTaskBtn.addEventListener('click', () => {
        taskIndex++;
        tasksContainer.appendChild(createTaskRow(taskIndex));
    });

    addChallengeBtn.addEventListener('click', () => {
        challengeIndex++;
        challengesContainer.appendChild(createChallengeRow(challengeIndex));
    });

    // Event delegation for remove buttons
    tasksContainer.addEventListener('click', (e) => {
        const btn = e.target.closest('.remove-task');
        if (btn && tasksContainer.children.length > 1) {
            btn.closest('.task-row').classList.add('row-exit');
            setTimeout(() => {
                btn.closest('.task-row').remove();
                renumberRows(tasksContainer, '.task-row');
            }, 200);
        }
    });

    challengesContainer.addEventListener('click', (e) => {
        const btn = e.target.closest('.remove-challenge');
        if (btn && challengesContainer.children.length > 1) {
            btn.closest('.challenge-row').classList.add('row-exit');
            setTimeout(() => {
                btn.closest('.challenge-row').remove();
                renumberRows(challengesContainer, '.challenge-row');
            }, 200);
        }
    });

    function renumberRows(container, selector) {
        container.querySelectorAll(selector).forEach((row, i) => {
            const num = i + 1;
            row.querySelector('span').textContent = num;
            // Show/hide remove button for first row
            const removeBtn = row.querySelector('.remove-task, .remove-challenge');
            if (removeBtn) {
                removeBtn.classList.toggle('invisible', num === 1 && container.children.length === 1);
            }
        });
    }

    // ── Form submission ────────────────────────────────────────────────

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Gather employee info
        const payload = {
            emp_id: form.emp_id.value.trim(),
            name: form.emp_name.value.trim(),
            department: form.department.value,
            section: form.section.value.trim(),
            designation: form.designation.value.trim(),
            reports_to: form.reports_to.value.trim(),
            location: form.location.value.trim(),
            functions: form.functions.value.trim(),
            tasks: [],
            challenges: [],
        };

        // Gather tasks
        tasksContainer.querySelectorAll('.task-row').forEach(row => {
            const desc = row.querySelector('textarea').value.trim();
            const priority = row.querySelector('select').value;
            if (desc) {
                payload.tasks.push({ description: desc, priority });
            }
        });

        // Gather challenges
        challengesContainer.querySelectorAll('.challenge-row').forEach(row => {
            const desc = row.querySelector('textarea').value.trim();
            if (desc) {
                payload.challenges.push({ description: desc });
            }
        });

        // Client-side validation
        if (!payload.emp_id || !payload.name || !payload.department || !payload.designation) {
            showToast('Please fill in all required employee fields.', 'error');
            return;
        }
        if (payload.tasks.length === 0) {
            showToast('Please add at least one task.', 'error');
            return;
        }
        if (payload.challenges.length === 0) {
            showToast('Please add at least one challenge.', 'error');
            return;
        }

        // Submit
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner mr-2"></span> Submitting...';

        try {
            const result = await API.submitForm(payload);
            showToast(`Submission #${result.id} recorded successfully!`, 'success');
            form.reset();
            // Reset dynamic rows to single
            tasksContainer.innerHTML = '';
            challengesContainer.innerHTML = '';
            taskIndex = 1;
            challengeIndex = 1;
            tasksContainer.appendChild(createTaskRow(1));
            challengesContainer.appendChild(createChallengeRow(1));
        } catch (err) {
            console.error(err);
            showToast(`Submission failed: ${err.message}`, 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = `
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                Submit Response
            `;
        }
    });

    // Initialize with one task and one challenge row
    tasksContainer.appendChild(createTaskRow(1));
    challengesContainer.appendChild(createChallengeRow(1));
});
