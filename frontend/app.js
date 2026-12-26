// API Base URL - will be set to the current origin by default
const API_BASE = window.location.origin;

// DOM Elements
const emailInput = document.getElementById('emailInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const emailDisplay = document.getElementById('emailDisplay');
const trustScoreDisplay = document.getElementById('trustScoreDisplay');
const trustScoreLabel = document.getElementById('trustScoreLabel');
const trustScoreFill = document.getElementById('trustScoreFill');
const redirectChain = document.getElementById('redirectChain');
const technicalChecklist = document.getElementById('technicalChecklist');

// Preset buttons
const preset1Btn = document.getElementById('preset1');
const preset2Btn = document.getElementById('preset2');
const preset3Btn = document.getElementById('preset3');

// File upload
const fileUpload = document.getElementById('fileUpload');

// Initialize the app
async function init() {
    try {
        const presets = await fetchPresets();
        setupPresetHandlers(presets);
        setupFileUpload();
        setupEventListeners();
    } catch (error) {
        console.error('Error initializing app:', error);
    }
}

// Fetch presets from the API
async function fetchPresets() {
    const response = await fetch(`${API_BASE}/api/presets`);
    if (!response.ok) {
        throw new Error(`Failed to fetch presets: ${response.status}`);
    }
    return await response.json();
}

// Setup preset button handlers
function setupPresetHandlers(presets) {
    const btns = [preset1Btn, preset2Btn, preset3Btn];
    btns.forEach((btn, i) => {
        if (!btn || !presets[i]) return;
        btn.textContent = presets[i].id.replace(/-/g, " ").replace(/\b\w/g, c => c.toUpperCase());
        btn.onclick = () => {
            populateEmailInput(presets[i].raw_email);
            analyzeEmail();
        };
    });
}

// Setup file upload handler
function setupFileUpload() {
    fileUpload.onchange = async (event) => {
        const file = event.target.files[0];
        if (file) {
            const content = await file.text();
            populateEmailInput(content);
        }
    };
}

// Setup event listeners
function setupEventListeners() {
    analyzeBtn.onclick = analyzeEmail;
}

// Populate email input with content
function populateEmailInput(content) {
    emailInput.value = content;
}

// Analyze the email
async function analyzeEmail() {
    const rawEmail = emailInput.value;
    if (!rawEmail.trim()) {
        alert('Please enter an email to analyze');
        return;
    }

    trustScoreDisplay.textContent = '...';
    trustScoreLabel.textContent = 'Scanning...';
    trustScoreFill.style.width = '0%';
    emailDisplay.innerHTML = '<p class="text-gray-400">Scanning email...</p>';

    try {
        const response = await fetch(`${API_BASE}/api/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                raw_email: rawEmail,
                use_demo_cache: true
            })
        });

        if (!response.ok) {
            throw new Error(`Analysis failed: ${response.status}`);
        }

        const result = await response.json();
        displayResults(result);
    } catch (error) {
        console.error('Error analyzing email:', error);
        alert('Error analyzing email: ' + error.message);
    }
}

// Escape HTML to prevent XSS
function escapeHtml(unsafe) {
    return unsafe
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Display analysis results
function displayResults(data) {
    // Update trust score
    trustScoreDisplay.textContent = data.trust_score;
    trustScoreLabel.textContent = data.verdict;
    
    // Update trust score bar color and width
    const score = data.trust_score;
    let barColor = 'bg-green-500';
    if (score < 50) {
        barColor = 'bg-red-500';
    } else if (score < 80) {
        barColor = 'bg-yellow-500';
    }
    trustScoreFill.className = `h-full rounded-full ${barColor}`;
    trustScoreFill.style.width = `${score}%`;

    // Display email with highlights
    const escapedEmail = escapeHtml(data.raw_email || emailInput.value);
    const highlightedEmail = highlightEmailContent(escapedEmail, data);
    emailDisplay.innerHTML = highlightedEmail;

    // Display redirect chain
    renderRedirectChain(data.url_analyses || []);

    // Display technical checklist
    renderTechnicalChecklist(data.technical_checks || []);
}

// Highlight email content with color-coded spans
function highlightEmailContent(emailContent, data) {
    let highlightedContent = emailContent;
    const tokens = [];

    const addToken = (html) => {
        const key = `%%XRAY_TOK_${tokens.length}%%`;
        tokens.push({ key, html });
        return key;
    };

    const escapeRegex = (str) => str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

    const urls = (data.url_analyses || [])
        .map(u => u.original_url)
        .filter(Boolean)
        .sort((a, b) => b.length - a.length);

    urls.forEach(originalUrl => {
        const escapedUrl = escapeHtml(originalUrl);
        const token = addToken(
            `<span class="highlight-red" data-tooltip="Risky URL: ${escapedUrl}" title="Risky URL: ${escapedUrl}">${escapedUrl}</span>`
        );
        highlightedContent = highlightedContent.split(escapedUrl).join(token);
    });

    const flags = [...(data.psychological_flags || [])]
        .filter(f => f && f.quote)
        .sort((a, b) => b.quote.length - a.quote.length);

    flags.forEach(flag => {
        const escapedQuote = escapeHtml(flag.quote);
        const tooltip = escapeHtml(`${flag.tactic || 'Red Flag'}: ${flag.explanation || ''}`);
        const regex = new RegExp(escapeRegex(escapedQuote), 'gi');
        highlightedContent = highlightedContent.replace(regex, (match) =>
            addToken(`<span class="highlight-amber" data-tooltip="${tooltip}" title="${tooltip}">${match}</span>`)
        );
    });

    tokens.forEach(({ key, html }) => {
        highlightedContent = highlightedContent.split(key).join(html);
    });

    return highlightedContent;
}

// Render redirect chain
function renderRedirectChain(urlAnalyses) {
    redirectChain.innerHTML = '';
    
    if (!urlAnalyses || urlAnalyses.length === 0) {
        redirectChain.innerHTML = '<p class="text-gray-400">No redirects to display</p>';
        return;
    }
    
    urlAnalyses.forEach((analysis, index) => {
        const chainItem = document.createElement('div');
        chainItem.className = 'p-3 bg-gray-800 rounded border border-gray-700';
        
        let chainHtml = `<strong>Step ${index + 1}:</strong> `;
        
        if (analysis.redirect_chain && analysis.redirect_chain.length > 0) {
            chainHtml += analysis.redirect_chain.map(url => `<span class="text-cyber-amber">${url}</span>`).join(' → ');
        } else {
            chainHtml += `<span class="text-cyber-amber">${analysis.original_url}</span>`;
        }
        
        chainHtml += `<br><small>Final Domain: ${analysis.final_domain}</small>`;
        
        if (analysis.domain_age_days !== undefined) {
            chainHtml += `<br><small>Domain age: ${analysis.domain_age_days} days</small>`;
        }
        
        if (analysis.typosquat_match) {
            chainHtml += `<br><span class="inline-block px-2 py-1 bg-red-900 text-red-200 rounded text-xs">Typosquatting: ${analysis.typosquat_match}</span>`;
        }
        
        chainItem.innerHTML = chainHtml;
        redirectChain.appendChild(chainItem);
    });
}

// Render technical checklist
function renderTechnicalChecklist(checks) {
    technicalChecklist.innerHTML = '';
    
    if (!checks || checks.length === 0) {
        technicalChecklist.innerHTML = '<p class="text-gray-400">No checks to display</p>';
        return;
    }
    
    checks.forEach(check => {
        const checkItem = document.createElement('div');
        checkItem.className = 'p-3 rounded border border-gray-700';
        
        const statusClass = check.status === 'pass' ? 'text-green-400' : 'text-red-400';
        const statusText = check.status === 'pass' ? 'PASS' : 'FAIL';
        
        checkItem.innerHTML = `
            <div class="flex justify-between items-start">
                <div>
                    <strong>${check.name}</strong>
                    <div class="text-sm mt-1">${check.detail}</div>
                </div>
                <div class="${statusClass} font-bold">${statusText}</div>
            </div>
            ${check.points_deducted ? `<div class="text-xs mt-1 text-gray-400">Points deducted: ${check.points_deducted}</div>` : ''}
        `;
        
        technicalChecklist.appendChild(checkItem);
    });
}

// Initialize the app when page loads
document.addEventListener('DOMContentLoaded', init);

// Auto-load email passed from the Dr.Xray Chrome extension "Deep Scan" button
async function checkExtensionHandoff() {
    const params = new URLSearchParams(window.location.search);
    const scanId = params.get('scan');
    if (!scanId) return;
    try {
        const res = await fetch(`/api/handoff/${encodeURIComponent(scanId)}`);
        if (!res.ok) {
            console.warn('Dr.Xray handoff status:', res.status);
            return;
        }
        const data = await res.json();
        const inputEl = document.getElementById('emailInput');
        const btnEl = document.getElementById('analyzeBtn');
        if (data.raw_email && inputEl) {
            inputEl.value = data.raw_email;
            inputEl.dispatchEvent(new Event('input', { bubbles: true }));
            window.history.replaceState({}, '', '/');
            if (btnEl) {
                setTimeout(() => btnEl.click(), 100);
            }
        }
    } catch (err) {
        console.error('Extension handoff failed:', err);
    }
}
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', checkExtensionHandoff);
} else {
    checkExtensionHandoff();
}
