// ============================================
// DATA COLLECTION APP - Public Form Logic
// ============================================

(function () {
    'use strict';

    // ---- State ----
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
    const btnSubmit = $('#btn-submit');
    const toastContainer = $('#toast-container');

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
    formEl.addEventListener('submit', async (e) => {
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

        const recordData = {
            name: $('#name').value.trim(),
            sex: $('#sex').value,
            dob: $('#dob').value,
            whatsapp: '+91' + $('#whatsapp').value.trim(),
            address: $('#address').value.trim(),
            occupation: $('#occupation').value.trim(),
            familyMembers: familyMembers
        };

        // Disable button to prevent double-submit
        btnSubmit.disabled = true;
        btnSubmit.innerHTML = 'Submitting...';

        try {
            const response = await fetch('/api/submit', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(recordData)
            });

            const result = await response.json();

            if (response.ok) {
                resetForm();
                showToast('Entry saved successfully!', 'success');
            } else {
                showToast(result.message || 'Error saving entry', 'error');
            }
        } catch (error) {
            console.error('Submission error:', error);
            showToast('Connection error failed to submit', 'error');
        } finally {
            // Re-enable button
            btnSubmit.disabled = false;
            btnSubmit.innerHTML = 'Submit Data';
        }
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

})();
