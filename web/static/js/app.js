// NetSage AI - Unified Client-side Logic
let allCases = [];

document.addEventListener('DOMContentLoaded', async () => {
    try {
        const res = await fetch('/api/cases');
        if (res.ok) {
            allCases = await res.json();
        }
    } catch (e) {}

    initAnalyticsCharts();
});

function loadCaseIntoWorkbench(caseId) {
    if (!caseId) return;
    const selected = allCases.find(c => c.case_id === caseId);
    if (!selected) return;

    document.getElementById('wbCaseId').value = selected.case_id;
    document.getElementById('wbSymptom').value = selected.symptom;
    document.getElementById('wbTopology').value = selected.topology_note;
    document.getElementById('wbShowOutputs').value = selected.show_outputs;
    
    runWorkbenchDiagnosis();
}

async function runWorkbenchDiagnosis() {
    const caseId = document.getElementById('wbCaseId').value || 'CUSTOM-001';
    const symptom = document.getElementById('wbSymptom').value.trim();
    const topology = document.getElementById('wbTopology').value.trim();
    const showOutputs = document.getElementById('wbShowOutputs').value.trim();

    if (!showOutputs) {
        showToast('Please provide show command outputs or select a case.', 'warning');
        return;
    }

    const btn = document.getElementById('btnRunDiagnose');
    if (btn) {
        btn.disabled = true;
        btn.innerText = 'Analyzing...';
    }

    try {
        const response = await fetch('/api/diagnose', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ case_id: caseId, symptom, topology_note: topology, show_outputs: showOutputs })
        });
        const data = await response.json();
        renderWorkbenchResults(data);
        showToast('Analysis completed successfully.', 'success');
    } catch (err) {
        showToast('Diagnosis failed: ' + err, 'error');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerText = '⚡ Run NetSage AI Diagnosis';
        }
    }
}

function renderWorkbenchResults(data) {
    const rf = data.rule_findings;
    const ai = data.ai_diagnosis;

    // 1. Rule Checker Card
    const ruleContainer = document.getElementById('wbRuleFindings');
    if (rf.total_violations === 0) {
        ruleContainer.innerHTML = '<div style="color: #34d399; font-size: 13px;">✔ PASS: No deterministic config violations detected.</div>';
    } else {
        ruleContainer.innerHTML = rf.violations.map(v => `
            <div style="margin-bottom: 0.5rem; padding: 0.5rem 0.75rem; background: rgba(0,0,0,0.25); border-left: 3px solid #f59e0b; border-radius: 4px;">
                <div style="display: flex; justify-content: space-between;">
                    <strong>[${v.rule_id}] ${v.title}</strong>
                    <span class="badge badge-${v.severity.toLowerCase()}">${v.severity}</span>
                </div>
                <div style="font-size: 12px; color: #94a3b8; margin-top: 0.2rem;">${v.finding}</div>
                <div style="font-size: 12px; color: #38bdf8; margin-top: 0.2rem;"><strong>Fix:</strong> ${v.recommendation}</div>
            </div>
        `).join('');
    }

    // 2. AI Root Cause Card
    const aiContainer = document.getElementById('wbAiDiagnosis');
    aiContainer.innerHTML = `
        <div style="display: flex; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center;">
            <span class="badge badge-${ai.confidence.toLowerCase()}">${ai.confidence} Confidence (${ai.confidence_score})</span>
            <span class="badge badge-medium">${ai.osi_layer}</span>
            <span class="badge badge-low">${ai.concept_tag}</span>
        </div>
        <div style="font-size: 13px; font-weight: 600; color: #f8fafc;">${ai.root_cause}</div>
        <div style="font-size: 12px; color: #94a3b8; margin-top: 0.35rem;">${ai.confidence_rationale}</div>
        <div style="font-size: 12px; margin-top: 0.5rem; color: #cbd5e1;">
            <strong>Next Verification Command:</strong> <code>${ai.next_command}</code>
        </div>
    `;

    // 3. Remediation CLI
    const fixes = Array.isArray(ai.fix_steps) ? ai.fix_steps.join('\n') : ai.fix_steps;
    document.getElementById('wbCliFix').innerText = fixes;

    // 4. Fill Review fields
    document.getElementById('revRootCause').value = ai.root_cause;
    document.getElementById('revFixSteps').value = fixes;
}

async function submitWorkbenchReview(verdict) {
    const caseId = document.getElementById('wbCaseId').value || 'CUSTOM-001';
    const rootCause = document.getElementById('revRootCause').value;
    const fixSteps = document.getElementById('revFixSteps').value;
    const notes = document.getElementById('revNotes').value;

    const payload = {
        case_id: caseId,
        reviewer_name: 'Senior Network Engineer',
        verdict: verdict,
        original_root_cause: rootCause,
        corrected_root_cause: rootCause,
        original_fix: fixSteps,
        corrected_fix: fixSteps,
        correction_rationale: notes || `Marked as ${verdict} during diagnostic session.`
    };

    try {
        const response = await fetch('/api/submit-review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (res.status === 'success') {
            showToast(`Case ${caseId} marked as ${verdict} and saved to review log.`, 'success');
        }
    } catch (e) {
        showToast('Error saving review: ' + e, 'error');
    }
}

function copyCliFix() {
    const text = document.getElementById('wbCliFix').innerText;
    navigator.clipboard.writeText(text);
    showToast('Remediation commands copied to clipboard!', 'success');
}

function showToast(msg, type = 'info') {
    const toast = document.getElementById('appToast');
    if (!toast) return;
    toast.innerText = msg;
    toast.style.display = 'block';
    if (type === 'success') toast.style.borderColor = '#10b981';
    else if (type === 'error') toast.style.borderColor = '#ef4444';
    else toast.style.borderColor = '#334155';

    setTimeout(() => {
        toast.style.display = 'none';
    }, 3000);
}

function filterCaseTable(category) {
    const rows = document.querySelectorAll('.case-table-row');
    const pills = document.querySelectorAll('.pill-btn');
    pills.forEach(p => p.classList.remove('active'));

    const activePill = Array.from(pills).find(p => p.innerText.toUpperCase().includes(category) || (category === 'ALL' && p.innerText.startsWith('All')));
    if (activePill) activePill.classList.add('active');

    rows.forEach(r => {
        if (category === 'ALL' || r.getAttribute('data-concept') === category) {
            r.style.display = '';
        } else {
            r.style.display = 'none';
        }
    });
}

function searchCaseTable(query) {
    const rows = document.querySelectorAll('.case-table-row');
    const q = query.toLowerCase();
    rows.forEach(r => {
        const text = r.innerText.toLowerCase();
        r.style.display = text.includes(q) ? '' : 'none';
    });
}

function initAnalyticsCharts() {
    const ctxOSI = document.getElementById('analyticsChartOSI');
    if (ctxOSI && window.osiData) {
        new Chart(ctxOSI, {
            type: 'doughnut',
            data: {
                labels: Object.keys(window.osiData),
                datasets: [{
                    data: Object.values(window.osiData),
                    backgroundColor: ['#ef4444', '#f59e0b', '#0284c7', '#8b5cf6', '#10b981'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 12 } }
                }
            }
        });
    }

    const ctxConcept = document.getElementById('analyticsChartConcept');
    if (ctxConcept && window.conceptData) {
        new Chart(ctxConcept, {
            type: 'bar',
            data: {
                labels: Object.keys(window.conceptData),
                datasets: [{
                    label: 'Cases',
                    data: Object.values(window.conceptData),
                    backgroundColor: '#0284c7',
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    x: { ticks: { color: '#94a3b8', font: { size: 11 } }, grid: { display: false } },
                    y: { ticks: { color: '#94a3b8', stepSize: 1 }, grid: { color: '#334155' } }
                },
                plugins: { legend: { display: false } }
            }
        });
    }
}
