// ============================================
// DATA COLLECTION APP - Main Application Logic
// ============================================

(function () {
    'use strict';

    // ---- State ----
    const STORAGE_KEY = 'datacollect_records';
    let records = loadRecords();
    let familyCount = 0;

    // ---- DOM References ----
    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => document.querySelectorAll(sel);

    const formEl = $('#data-form');
    const familyCountInput = $('#family-count');
    const familyContainer = $('#family-members-container');
    const btnPlus = $('#btn-plus');
    const btnMinus = $('#btn-minus');
    const btnReset = $('#btn-reset');
    const btnExportSidebar = $('#btn-export-sidebar');
    const btnExportRecords = $('#btn-export-records');
    const btnClearAll = $('#btn-clear-all');
    const recordsContainer = $('#records-container');
    const emptyState = $('#empty-state');
    const recordCountBadge = $('#record-count-badge');
    const recordsSubtitle = $('#records-subtitle');
    const modalOverlay = $('#modal-overlay');
    const modalCancel = $('#modal-cancel');
    const modalConfirm = $('#modal-confirm');
    const toastContainer = $('#toast-container');

    // Dashboard references
    const statForms = $('#stat-forms');
    const statPeople = $('#stat-people');
    const statAvgFamily = $('#stat-avg-family');
    const statMale = $('#stat-male');
    const statFemale = $('#stat-female');
    const statOther = $('#stat-other');
    const barMale = $('#bar-male');
    const barFemale = $('#bar-female');
    const barOther = $('#bar-other');

    // ---- Navigation ----
    const mobileMenuBtn = $('#mobile-menu-btn');
    const appContainer = $('.app-container');

    if (mobileMenuBtn) {
        mobileMenuBtn.addEventListener('click', () => {
            appContainer.classList.toggle('menu-open');
        });
    }

    // Close sidebar on mobile when clicking outside
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768 && appContainer.classList.contains('menu-open')) {
            if (!e.target.closest('#sidebar') && !e.target.closest('#mobile-menu-btn')) {
                appContainer.classList.remove('menu-open');
            }
        }
    });

    $$('.nav-item').forEach(btn => {
        btn.addEventListener('click', () => {
            const targetView = btn.dataset.view;
            $$('.nav-item').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            $$('.view').forEach(v => v.classList.remove('active'));
            $(`#${targetView}`).classList.add('active');

            // Close mobile menu on navigate
            if (window.innerWidth <= 768) {
                appContainer.classList.remove('menu-open');
            }

            if (targetView === 'records-view') renderRecords();
            if (targetView === 'dashboard-view') renderDashboard();
        });
    });

    // ---- Family Member Count Stepper ----
    btnPlus.addEventListener('click', () => {
        if (familyCount < 20) {
            familyCount++;
            familyCountInput.value = familyCount;
            updateFamilyMembers();
        }
    });

    btnMinus.addEventListener('click', () => {
        if (familyCount > 0) {
            familyCount--;
            familyCountInput.value = familyCount;
            updateFamilyMembers();
        }
    });

    function updateFamilyMembers() {
        const currentCards = familyContainer.querySelectorAll('.family-member-card');
        const currentCount = currentCards.length;

        if (familyCount > currentCount) {
            // Add new cards
            for (let i = currentCount + 1; i <= familyCount; i++) {
                const card = createFamilyMemberCard(i);
                familyContainer.appendChild(card);
            }
        } else if (familyCount < currentCount) {
            // Remove excess cards from the end
            for (let i = currentCount; i > familyCount; i--) {
                const card = familyContainer.lastElementChild;
                card.style.animation = 'fadeOut 0.2s ease forwards';
                setTimeout(() => card.remove(), 200);
            }
        }
    }

    function createFamilyMemberCard(index) {
        const card = document.createElement('div');
        card.className = 'family-member-card';
        card.dataset.index = index;
        card.innerHTML = `
            <div class="member-header">
                <div class="member-number">${index}</div>
                <span class="member-title">Family Member ${index}</span>
            </div>
            <div class="member-fields">
                <div class="form-group">
                    <label for="fm-name-${index}">Name <span class="required">*</span></label>
                    <input type="text" id="fm-name-${index}" name="fm-name-${index}" placeholder="Member name" required>
                    <span class="error-msg" id="fm-name-${index}-error"></span>
                </div>
                <div class="form-group">
                    <label for="fm-sex-${index}">Sex <span class="required">*</span></label>
                    <select id="fm-sex-${index}" name="fm-sex-${index}" required>
                        <option value="" disabled selected>Select Sex</option>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                    </select>
                    <span class="error-msg" id="fm-sex-${index}-error"></span>
                </div>
                <div class="form-group">
                    <label for="fm-relationship-${index}">Relationship <span class="required">*</span></label>
                    <select id="fm-relationship-${index}" name="fm-relationship-${index}" required>
                        <option value="" disabled selected>Select Relationship</option>
                        <option value="Spouse">Spouse</option>
                        <option value="Child">Child</option>
                        <option value="Parent">Parent</option>
                        <option value="Sibling">Sibling</option>
                        <option value="Other">Other</option>
                    </select>
                    <span class="error-msg" id="fm-relationship-${index}-error"></span>
                </div>
                <div class="form-group">
                    <label for="fm-dob-${index}">Date of Birth <span class="required">*</span></label>
                    <input type="date" id="fm-dob-${index}" name="fm-dob-${index}" required>
                    <span class="error-msg" id="fm-dob-${index}-error"></span>
                </div>
                <div class="form-group">
                    <label for="fm-occupation-${index}">Occupation <span class="required">*</span></label>
                    <input type="text" id="fm-occupation-${index}" name="fm-occupation-${index}" placeholder="Occupation" required>
                    <span class="error-msg" id="fm-occupation-${index}-error"></span>
                </div>
            </div>
        `;
        return card;
    }

    // ---- Form Validation ----
    function validateForm() {
        let isValid = true;

        // Clear previous errors
        $$('.error-msg').forEach(el => el.textContent = '');
        $$('input.error, textarea.error').forEach(el => el.classList.remove('error'));

        // Name
        const name = $('#name').value.trim();
        if (!name) {
            setError('name', 'Full name is required');
            isValid = false;
        }

        // Sex
        const sex = $('#sex').value;
        if (!sex) {
            setError('sex', 'Sex is required');
            isValid = false;
        }

        // DOB
        const dob = $('#dob').value;
        if (!dob) {
            setError('dob', 'Date of birth is required');
            isValid = false;
        }

        // WhatsApp
        const whatsapp = $('#whatsapp').value.trim();
        if (!whatsapp) {
            setError('whatsapp', 'WhatsApp number is required');
            isValid = false;
        } else if (!/^\d{10}$/.test(whatsapp)) {
            setError('whatsapp', 'Enter a valid 10-digit number');
            isValid = false;
        }

        // Address
        const address = $('#address').value.trim();
        if (!address) {
            setError('address', 'Address is required');
            isValid = false;
        }

        // Occupation
        const occupation = $('#occupation').value.trim();
        if (!occupation) {
            setError('occupation', 'Occupation is required');
            isValid = false;
        }

        // Family members validation
        for (let i = 1; i <= familyCount; i++) {
            const fmName = $(`#fm-name-${i}`);
            const fmSex = $(`#fm-sex-${i}`);
            const fmRelationship = $(`#fm-relationship-${i}`);
            const fmDob = $(`#fm-dob-${i}`);
            const fmOccupation = $(`#fm-occupation-${i}`);

            if (fmName && !fmName.value.trim()) {
                setError(`fm-name-${i}`, 'Name is required');
                isValid = false;
            }
            if (fmSex && !fmSex.value) {
                setError(`fm-sex-${i}`, 'Sex is required');
                isValid = false;
            }
            if (fmRelationship && !fmRelationship.value) {
                setError(`fm-relationship-${i}`, 'Relationship is required');
                isValid = false;
            }
            if (fmDob && !fmDob.value) {
                setError(`fm-dob-${i}`, 'DOB is required');
                isValid = false;
            }
            if (fmOccupation && !fmOccupation.value.trim()) {
                setError(`fm-occupation-${i}`, 'Occupation is required');
                isValid = false;
            }
        }

        return isValid;
    }

    function setError(fieldId, message) {
        const errorEl = $(`#${fieldId}-error`);
        const inputEl = $(`#${fieldId}`);
        if (errorEl) errorEl.textContent = message;
        if (inputEl) inputEl.classList.add('error');
    }

    // ---- Form Submission ----
    formEl.addEventListener('submit', (e) => {
        e.preventDefault();
        if (!validateForm()) {
            showToast('Please fix the errors in the form', 'error');
            return;
        }

        const familyMembers = [];
        for (let i = 1; i <= familyCount; i++) {
            familyMembers.push({
                name: $(`#fm-name-${i}`).value.trim(),
                sex: $(`#fm-sex-${i}`).value,
                relationship: $(`#fm-relationship-${i}`).value,
                dob: $(`#fm-dob-${i}`).value,
                occupation: $(`#fm-occupation-${i}`).value.trim()
            });
        }

        const record = {
            id: generateId(),
            name: $('#name').value.trim(),
            sex: $('#sex').value,
            dob: $('#dob').value,
            whatsapp: '+91' + $('#whatsapp').value.trim(),
            address: $('#address').value.trim(),
            occupation: $('#occupation').value.trim(),
            familyMemberCount: familyCount,
            familyMembers: familyMembers,
            createdAt: new Date().toISOString()
        };

        records.push(record);
        saveRecords();
        updateBadge();
        resetForm();
        showToast('Entry saved successfully!', 'success');
    });

    // ---- Reset ----
    btnReset.addEventListener('click', resetForm);

    function resetForm() {
        formEl.reset();
        familyCount = 0;
        familyCountInput.value = 0;
        familyContainer.innerHTML = '';
        $$('.error-msg').forEach(el => el.textContent = '');
        $$('input.error, textarea.error').forEach(el => el.classList.remove('error'));
    }

    // ---- Dashboard Rendering ----
    function renderDashboard() {
        const totalForms = records.length;
        let totalFamilyMembers = 0;
        let males = 0;
        let females = 0;
        let others = 0;
        let missingSex = 0;

        records.forEach(r => {
            totalFamilyMembers += r.familyMembers ? r.familyMembers.length : 0;

            if (r.sex === 'Male') males++;
            else if (r.sex === 'Female') females++;
            else if (r.sex === 'Other') others++;
            else missingSex++;

            if (r.familyMembers) {
                r.familyMembers.forEach(fm => {
                    if (fm.sex === 'Male') males++;
                    else if (fm.sex === 'Female') females++;
                    else if (fm.sex === 'Other') others++;
                    else missingSex++;
                });
            }
        });

        const totalPeople = totalForms + totalFamilyMembers;
        const avgFamily = totalForms > 0 ? (totalFamilyMembers / totalForms).toFixed(1) : 0;

        const totalWithSex = males + females + others + missingSex;
        const malePct = totalWithSex > 0 ? (males / totalWithSex) * 100 : 0;
        const femalePct = totalWithSex > 0 ? (females / totalWithSex) * 100 : 0;
        const otherPct = totalWithSex > 0 ? (others / totalWithSex) * 100 : 0;

        if (statForms) statForms.textContent = totalForms;
        if (statPeople) statPeople.textContent = totalPeople;
        if (statAvgFamily) statAvgFamily.textContent = avgFamily;

        if (statMale) statMale.textContent = males;
        if (statFemale) statFemale.textContent = females;
        if (statOther) statOther.textContent = others;

        if (barMale) barMale.style.width = malePct + '%';
        if (barFemale) barFemale.style.width = femalePct + '%';
        if (barOther) barOther.style.width = otherPct + '%';
    }

    // ---- Records Rendering ----
    function renderRecords() {
        // Remove all record cards but keep empty state
        recordsContainer.querySelectorAll('.record-card').forEach(el => el.remove());

        if (records.length === 0) {
            emptyState.style.display = 'block';
            recordsSubtitle.textContent = '0 entries collected';
            return;
        }

        emptyState.style.display = 'none';
        recordsSubtitle.textContent = `${records.length} ${records.length === 1 ? 'entry' : 'entries'} collected`;

        records.slice().reverse().forEach(record => {
            const card = createRecordCard(record);
            recordsContainer.appendChild(card);
        });
    }

    function createRecordCard(record) {
        const card = document.createElement('div');
        card.className = 'record-card';
        card.dataset.id = record.id;

        const initials = record.name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);

        let familyHtml = '';
        if (record.familyMembers && record.familyMembers.length > 0) {
            familyHtml = `
                <div class="record-family-section">
                    <div class="family-section-header">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                        Family Members (${record.familyMembers.length})
                    </div>
                    <table class="family-table">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Name</th>
                                <th>Sex</th>
                                <th>Relationship</th>
                                <th>Date of Birth</th>
                                <th>Occupation</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${record.familyMembers.map((fm, idx) => `
                                <tr>
                                    <td>${idx + 1}</td>
                                    <td>${escapeHtml(fm.name)}</td>
                                    <td>${escapeHtml(fm.sex || '')}</td>
                                    <td>${escapeHtml(fm.relationship || '')}</td>
                                    <td>${formatDate(fm.dob)}</td>
                                    <td>${escapeHtml(fm.occupation)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            `;
        }

        card.innerHTML = `
            <div class="record-card-header">
                <div class="record-main-info">
                    <div class="record-avatar">${initials}</div>
                    <div>
                        <div class="record-name">${escapeHtml(record.name)}</div>
                        <div class="record-meta">
                            <span>${escapeHtml(record.occupation)}</span>
                            <span>•</span>
                            <span>${formatDate(record.dob)}</span>
                            ${record.familyMembers.length > 0 ? `<span>• ${record.familyMembers.length} family members</span>` : ''}
                        </div>
                    </div>
                </div>
                <div class="record-actions">
                    <button class="btn-icon btn-delete-record" title="Delete record" data-id="${record.id}">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                    <svg class="chevron-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>
                </div>
            </div>
            <div class="record-card-body">
                <div class="record-details">
                    <div class="detail-item">
                        <span class="detail-label">Full Name</span>
                        <span class="detail-value">${escapeHtml(record.name)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Sex</span>
                        <span class="detail-value">${escapeHtml(record.sex || '')}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Date of Birth</span>
                        <span class="detail-value">${formatDate(record.dob)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">WhatsApp</span>
                        <span class="detail-value">${escapeHtml(record.whatsapp)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Occupation</span>
                        <span class="detail-value">${escapeHtml(record.occupation)}</span>
                    </div>
                    <div class="detail-item full-span">
                        <span class="detail-label">Address</span>
                        <span class="detail-value">${escapeHtml(record.address)}</span>
                    </div>
                </div>
                ${familyHtml}
            </div>
        `;

        // Toggle expand/collapse
        card.querySelector('.record-card-header').addEventListener('click', (e) => {
            if (e.target.closest('.btn-delete-record')) return;
            card.classList.toggle('expanded');
        });

        // Delete individual record
        card.querySelector('.btn-delete-record').addEventListener('click', (e) => {
            e.stopPropagation();
            const id = e.currentTarget.dataset.id;
            records = records.filter(r => r.id !== id);
            saveRecords();
            updateBadge();
            card.style.animation = 'fadeOut 0.3s ease forwards';
            setTimeout(() => {
                card.remove();
                if (records.length === 0) emptyState.style.display = 'block';
                recordsSubtitle.textContent = `${records.length} ${records.length === 1 ? 'entry' : 'entries'} collected`;
            }, 300);
            showToast('Record deleted', 'info');
        });

        return card;
    }

    // ---- Clear All ----
    btnClearAll.addEventListener('click', () => {
        if (records.length === 0) {
            showToast('No records to delete', 'info');
            return;
        }
        modalOverlay.classList.add('active');
    });

    modalCancel.addEventListener('click', () => modalOverlay.classList.remove('active'));
    modalOverlay.addEventListener('click', (e) => {
        if (e.target === modalOverlay) modalOverlay.classList.remove('active');
    });

    modalConfirm.addEventListener('click', () => {
        records = [];
        saveRecords();
        updateBadge();
        renderRecords();
        modalOverlay.classList.remove('active');
        showToast('All records deleted', 'info');
    });

    // ---- CSV Export ----
    function exportCSV() {
        if (records.length === 0) {
            showToast('No records to export', 'error');
            return;
        }

        // Determine max family members for columns
        const maxFamily = Math.max(...records.map(r => r.familyMembers ? r.familyMembers.length : 0), 0);

        // Build header
        const headers = ['Name', 'Sex', 'Date of Birth', 'WhatsApp Number', 'Address', 'Occupation', 'Number of Family Members'];
        for (let i = 1; i <= maxFamily; i++) {
            headers.push(`Family Member ${i} Name`);
            headers.push(`Family Member ${i} Sex`);
            headers.push(`Family Member ${i} Relationship`);
            headers.push(`Family Member ${i} DOB`);
            headers.push(`Family Member ${i} Occupation`);
        }

        // Build rows
        const rows = records.map(record => {
            const familyCount = record.familyMembers ? record.familyMembers.length : 0;
            const row = [
                csvEscape(record.name),
                csvEscape(record.sex || ''),
                record.dob,
                record.whatsapp,
                csvEscape(record.address),
                csvEscape(record.occupation),
                familyCount
            ];

            for (let i = 0; i < maxFamily; i++) {
                if (record.familyMembers && record.familyMembers[i]) {
                    row.push(csvEscape(record.familyMembers[i].name));
                    row.push(csvEscape(record.familyMembers[i].sex || ''));
                    row.push(csvEscape(record.familyMembers[i].relationship || ''));
                    row.push(record.familyMembers[i].dob);
                    row.push(csvEscape(record.familyMembers[i].occupation));
                } else {
                    row.push('', '', '', '', '');
                }
            }
            return row.join(',');
        });

        const csv = [headers.join(','), ...rows].join('\n');
        // Add BOM to ensure proper encoding in Excel
        const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `people_data_${new Date().toISOString().split('T')[0]}.csv`;
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        showToast('CSV file downloaded!', 'success');
    }

    btnExportSidebar.addEventListener('click', exportCSV);
    btnExportRecords.addEventListener('click', exportCSV);

    // ---- Storage ----
    function loadRecords() {
        try {
            const data = localStorage.getItem(STORAGE_KEY);
            return data ? JSON.parse(data) : [];
        } catch {
            return [];
        }
    }

    function saveRecords() {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(records));
    }

    function updateBadge() {
        recordCountBadge.textContent = records.length;
    }

    // ---- Utilities ----
    function generateId() {
        return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
    }

    function formatDate(dateStr) {
        if (!dateStr) return '';
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
    }

    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    function csvEscape(str) {
        if (!str) return '';
        if (str.includes(',') || str.includes('"') || str.includes('\n')) {
            return '"' + str.replace(/"/g, '""') + '"';
        }
        return str;
    }

    function showToast(message, type = 'info') {
        const icons = {
            success: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
            error: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
            info: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
        };

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <span class="toast-icon ${type}">${icons[type]}</span>
            <span class="toast-message">${message}</span>
        `;

        toastContainer.appendChild(toast);
        setTimeout(() => {
            toast.classList.add('toast-out');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // ---- Add fadeOut keyframe dynamically ----
    const styleSheet = document.createElement('style');
    styleSheet.textContent = `
        @keyframes fadeOut {
            from { opacity: 1; transform: translateY(0) scale(1); }
            to { opacity: 0; transform: translateY(-8px) scale(0.98); }
        }
    `;
    document.head.appendChild(styleSheet);

    // ---- Init ----
    updateBadge();
    renderDashboard();

})();
