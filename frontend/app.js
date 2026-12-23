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
    preset1Btn.onclick = () => populateEmailInput(presets[0].email_content);
    preset2Btn.onclick = () => populateEmailInput(presets[1].email_content);
    preset3Btn.onclick = () => populateEmailInput(presets[2].email_content);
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
    // Start with the plain email content
    let highlightedContent = emailContent;
    
    // Apply URL highlights
    if (data.url_analyses && data.url_analyses.length > 0) {
        data.url_analyses.forEach(urlAnalysis => {
            const originalUrl = urlAnalysis.original_url;
            if (originalUrl) {
                const escapedUrl = escapeHtml(originalUrl);
                const highlightClass = 'highlight-red';
                highlightedContent = highlightedContent.split(escapedUrl).join(
                    `<span class="${highlightClass}" data-tooltip="Risky URL: ${escapedUrl}">${escapedUrl}</span>`
                );
            }
        });
    }
    
    // Apply psychological flag highlights
    if (data.psychological_flags && data.psychological_flags.length > 0) {
        data.psychological_flags.forEach(flag => {
            const quote = flag.quote;
            if (quote) {
                const escapedQuote = escapeHtml(quote);
                const highlightClass = 'highlight-amber';
                highlightedContent = highlightedContent.split(escapedQuote).join(
                    `<span class="${highlightClass}" data-tooltip="${flag.tactic}: ${flag.explanation}">${escapedQuote}</span>`
                );
            }
        });
    }
    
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