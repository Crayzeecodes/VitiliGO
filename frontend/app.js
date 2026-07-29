// API Configuration
const API_BASE = "http://127.0.0.1:8000/api";
// Base URL for static files (uploads) — must point at the backend, not the frontend origin
const SERVER_BASE = API_BASE.replace(/\/api$/, "");


// Session & Memory State (stored strictly in memory variables)
let sessionUserId = null;
let sessionUserEmail = null;
let sessionUserName = null;
let sessionPatientId = null;  // patient_id returned by /api/login
let activePatientId = null;
let cachedPatches = [];

// DOM Elements
const loginOverlay = document.getElementById("login-overlay");
const loginForm = document.getElementById("login-form");
const loginEmailInput = document.getElementById("login-email");
const loginNameInput = document.getElementById("login-name");
const loginSubmitBtn = document.getElementById("login-submit-btn");
const loginError = document.getElementById("login-error");
const quickJaneBtn = document.getElementById("quick-jane-btn");
const quickJohnBtn = document.getElementById("quick-john-btn");

const userProfileBadge = document.getElementById("user-profile-badge");
const userDisplayName = document.getElementById("user-display-name");
const logoutBtn = document.getElementById("logout-btn");
const globalPatientSelect = document.getElementById("global-patient-select");

// UV Elements
const uvLoading = document.getElementById("uv-loading");
const uvContent = document.getElementById("uv-content");
const uvValue = document.getElementById("uv-value");
const uvRiskPill = document.getElementById("uv-risk-pill");
const uvLocationText = document.getElementById("uv-location-text");
const uvWarningBox = document.getElementById("uv-warning-box");
const uvWarningText = document.getElementById("uv-warning-text");
const refreshUvBtn = document.getElementById("refresh-uv-btn");
const manualUvForm = document.getElementById("manual-uv-form");
const latInput = document.getElementById("lat-input");
const lonInput = document.getElementById("lon-input");

// Patches Elements
const patchesLoading = document.getElementById("patches-loading");
const patchesList = document.getElementById("patches-list");
const patchDetailsPanel = document.getElementById("patch-details-panel");
const selectedPatchTitle = document.getElementById("selected-patch-title");
const treatmentsList = document.getElementById("treatments-list");
const triggersList = document.getElementById("triggers-list");
const closeDetailsBtn = document.getElementById("close-details-btn");

const toggleAddPatchBtn = document.getElementById("toggle-add-patch-btn");
const addPatchBox = document.getElementById("add-patch-box");
const addPatchForm = document.getElementById("add-patch-form");
const patchLocationInput = document.getElementById("patch-location-input");
const patchNotesInput = document.getElementById("patch-notes-input");
const addPatchSubmitBtn = document.getElementById("add-patch-submit-btn");
const addPatchError = document.getElementById("add-patch-error");
const closeAddPatchBtn = document.getElementById("close-add-patch-btn");

// Measurement Elements
const measurementForm = document.getElementById("measurement-form");
const measurePatchSelect = document.getElementById("measure-patch-select");
const measureFileInput = document.getElementById("measure-file-input");
const fileNameDisplay = document.getElementById("file-name-display");
const measureNotesInput = document.getElementById("measure-notes");
const measureSubmitBtn = document.getElementById("measure-submit-btn");
const measurementResult = document.getElementById("measurement-result");
const resultAreaVal = document.getElementById("result-area-val");
const resultNoteText = document.getElementById("result-note-text");
const resultDebugContainer = document.getElementById("result-debug-container");
const resultDebugImg = document.getElementById("result-debug-img");

// Chat Elements
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatSendBtn = document.getElementById("chat-send-btn");

// Progress Summary Elements
const progressPatchSelect = document.getElementById("progress-patch-select");
const progressLoading = document.getElementById("progress-loading");
const progressDisplay = document.getElementById("progress-display");
const progressStatusPill = document.getElementById("progress-status-pill");
const progressMeasurementCount = document.getElementById("progress-measurement-count");
const progressSummaryText = document.getElementById("progress-summary-text");
const progressMeasurementsHistory = document.getElementById("progress-measurements-history");

// Journal Elements
const journalForm = document.getElementById("journal-form");
const journalTextInput = document.getElementById("journal-text-input");
const journalSubmitBtn = document.getElementById("journal-submit-btn");
const journalQuoteBox = document.getElementById("journal-quote-box");
const journalQuoteText = document.getElementById("journal-quote-text");
const journalLoading = document.getElementById("journal-loading");
const journalEntriesList = document.getElementById("journal-entries-list");


// ─── UTILITY FUNCTIONS ────────────────────────────────────────────────────────

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/**
 * Lightweight Markdown → HTML renderer for chat bubbles.
 * Supports: **bold**, *italic*, `code`, bullet lists (- item), numbered lists, and newlines.
 */
function renderMarkdown(text) {
  if (!text) return "";
  let html = escapeHtml(text);

  // Bold: **text** or __text__
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/__(.+?)__/g, "<strong>$1</strong>");

  // Italic: *text* or _text_
  html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
  html = html.replace(/_(.+?)_/g, "<em>$1</em>");

  // Inline code: `code`
  html = html.replace(/`(.+?)`/g, "<code>$1</code>");

  // Bullet list items: lines starting with "- " or "* "
  html = html.replace(/^[-*]\s+(.+)$/gm, "<li>$1</li>");
  html = html.replace(/(<li>.*<\/li>)/s, "<ul>$1</ul>");

  // Numbered lists: lines starting with "1. ", "2. " etc.
  html = html.replace(/^\d+\.\s+(.+)$/gm, "<li>$1</li>");

  // Newlines → <br>
  html = html.replace(/\n/g, "<br>");

  return html;
}


// ─── INITIALIZATION ──────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  // Don't pre-read the select value — activePatientId is set after login

  // Check in-memory user session
  checkSessionState();

  // Login event listeners
  loginForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const email = loginEmailInput.value.trim();
    const name = loginNameInput.value.trim();
    if (email && name) {
      performLogin(email, name);
    }
  });

  quickJaneBtn.addEventListener("click", () => {
    performLogin("jane.doe@example.com", "Jane Doe");
  });

  quickJohnBtn.addEventListener("click", () => {
    performLogin("john.smith@example.com", "John Smith");
  });

  logoutBtn.addEventListener("click", () => {
    logoutSession();
  });

  // Global Patient Select listener
  globalPatientSelect.addEventListener("change", (e) => {
    activePatientId = parseInt(e.target.value, 10);
    if (sessionUserId) {
      loadPatientPatches(activePatientId);
    }
    patchDetailsPanel.classList.add("hidden");
  });

  refreshUvBtn.addEventListener("click", () => {
    initUvRisk();
  });

  manualUvForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const lat = parseFloat(latInput.value);
    const lon = parseFloat(lonInput.value);
    if (!isNaN(lat) && !isNaN(lon)) {
      fetchUvRisk(lat, lon);
    }
  });

  measureFileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      fileNameDisplay.textContent = `Selected: ${e.target.files[0].name}`;
    } else {
      fileNameDisplay.textContent = "";
    }
  });

  measurementForm.addEventListener("submit", handleMeasurementUpload);
  chatForm.addEventListener("submit", handleChatSubmit);
  closeDetailsBtn.addEventListener("click", () => patchDetailsPanel.classList.add("hidden"));

  toggleAddPatchBtn.addEventListener("click", () => {
    addPatchBox.classList.toggle("hidden");
    addPatchError.classList.add("hidden");
  });

  closeAddPatchBtn.addEventListener("click", () => {
    addPatchBox.classList.add("hidden");
  });

  addPatchForm.addEventListener("submit", handleAddPatchSubmit);

  progressPatchSelect.addEventListener("change", (e) => {
    const patchId = e.target.value;
    if (patchId && sessionUserId) {
      loadProgressSummary(patchId);
    } else {
      progressDisplay.classList.add("hidden");
    }
  });

  journalForm.addEventListener("submit", handleJournalSubmit);
});


// ─── AUTH & SESSION MODULE ───────────────────────────────────────────────────

function checkSessionState() {
  if (!sessionUserId) {
    // Show login modal gate
    loginOverlay.classList.remove("hidden");
    userProfileBadge.classList.add("hidden");
  } else {
    // Session active
    loginOverlay.classList.add("hidden");
    userProfileBadge.classList.remove("hidden");
    userDisplayName.textContent = `${sessionUserName} (User #${sessionUserId})`;
  }
}

async function performLogin(email, name) {
  loginError.classList.add("hidden");
  loginSubmitBtn.disabled = true;
  loginSubmitBtn.innerHTML = '<div class="spinner"></div> <span>Signing in...</span>';

  try {
    const res = await fetch(`${API_BASE}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, name }),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Login failed (Status ${res.status})`);
    }

    const data = await res.json();
    console.log("[LOGIN RESPONSE]:", data);
    sessionUserId = data.user_id;
    sessionPatientId = data.patient_id;
    sessionUserEmail = data.email;
    sessionUserName = data.name;

    // Set active patient to the user's own patient profile returned by login
    activePatientId = sessionPatientId;

    // Update patient selector to show only this user's patient
    globalPatientSelect.innerHTML =
      `<option value="${sessionPatientId}" selected>${escapeHtml(sessionUserName)} (Patient #${sessionPatientId})</option>`;
    globalPatientSelect.value = String(sessionPatientId);

    checkSessionState();

    // Load data after successful login
    initUvRisk();
    loadGreeting(sessionUserId);
    console.log(`[LOGIN COMPLETE] Triggering loadPatientPatches for activePatientId=${activePatientId}`);
    loadPatientPatches(activePatientId);
    loadJournalEntries(activePatientId);

  } catch (err) {
    console.error("Login error:", err);
    loginError.textContent = err.message || "Failed to log in. Is backend running at port 8000?";
    loginError.classList.remove("hidden");
  } finally {
    loginSubmitBtn.disabled = false;
    loginSubmitBtn.innerHTML = '<span>Sign In / Register</span>';
  }
}

async function loadGreeting(userId) {
  if (!userId) return;
  try {
    const res = await fetch(`${API_BASE}/greeting?user_id=${userId}`);
    if (res.ok) {
      const data = await res.json();
      const greetingBanner = document.getElementById("greeting-banner");
      const greetingText = document.getElementById("greeting-text");
      if (greetingBanner && greetingText) {
        greetingText.textContent = data.message;
        greetingBanner.classList.remove("hidden");
      }
    }
  } catch (err) {
    console.error("Failed to load greeting:", err);
  }
}

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast-message toast-${type}`;
  toast.innerHTML = `<span class="toast-icon">${type === "success" ? "🌱" : "ℹ️"}</span> <span>${escapeHtml(message)}</span>`;

  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("fade-out");
    setTimeout(() => toast.remove(), 400);
  }, 4500);
}

function logoutSession() {
  sessionUserId = null;
  sessionPatientId = null;
  sessionUserEmail = null;
  sessionUserName = null;
  activePatientId = null;

  // Restore the original seed-user options in the dropdown
  globalPatientSelect.innerHTML = `
    <option value="1">Jane Doe (Patient #1)</option>
    <option value="2" selected>John Smith (Patient #2)</option>
  `;

  checkSessionState();
}


// ─── UV RISK MODULE ──────────────────────────────────────────────────────────

function initUvRisk() {
  uvLoading.classList.remove("hidden");
  uvContent.classList.add("hidden");

  if ("geolocation" in navigator) {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        fetchUvRisk(pos.coords.latitude, pos.coords.longitude);
      },
      (err) => {
        console.warn("Geolocation permission denied or failed. Falling back to default Pune coords.", err);
        // Default fallback: Pune, India (18.5679, 73.9143)
        fetchUvRisk(18.5679, 73.9143, "Pune, India (Fallback)");
      },
      { timeout: 8000 }
    );
  } else {
    // Fallback if browser doesn't support geolocation
    fetchUvRisk(18.5679, 73.9143, "Pune, India (Fallback)");
  }
}

async function fetchUvRisk(lat, lon, labelOverride = null) {
  uvLoading.classList.remove("hidden");
  uvContent.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/uv-risk?lat=${lat}&lon=${lon}`);
    if (!res.ok) {
      throw new Error(`HTTP error ${res.status}`);
    }
    const data = await res.json();
    renderUvDisplay(data, labelOverride);
  } catch (err) {
    console.error("Failed to fetch UV risk:", err);
    uvLoading.innerHTML = `<span style="color: var(--risk-veryhigh)">Failed to fetch UV data. Make sure backend is running at ${API_BASE}.</span>`;
  }
}

function renderUvDisplay(data, labelOverride) {
  uvLoading.classList.add("hidden");
  uvContent.classList.remove("hidden");

  uvValue.textContent = typeof data.uv_index === "number" ? data.uv_index.toFixed(1) : data.uv_index;

  const riskClass = `risk-${data.risk_level.replace(" ", "-")}`;
  uvRiskPill.className = `risk-pill ${riskClass}`;
  uvRiskPill.textContent = data.risk_level.toUpperCase();

  const locationStr = labelOverride || `Lat: ${data.lat.toFixed(4)}°, Lon: ${data.lon.toFixed(4)}°`;
  uvLocationText.textContent = locationStr;

  if (data.warning) {
    uvWarningBox.classList.remove("hidden");
    uvWarningText.textContent = data.warning;
  } else {
    uvWarningBox.classList.add("hidden");
  }
}


// ─── PATCHES & HISTORY MODULE ────────────────────────────────────────────────

async function loadPatientPatches(patientId) {
  if (!sessionUserId) return;

  patchesLoading.classList.remove("hidden");
  patchesList.innerHTML = "";
  measurePatchSelect.innerHTML = '<option value="">Select a patch...</option>';

  try {
    const url = `${API_BASE}/patches/${patientId}?user_id=${sessionUserId}`;
    console.log(`[PATCH FETCH CALL]: GET ${url}`);
    const res = await fetch(url);
    console.log(`[PATCH FETCH RESPONSE STATUS]: ${res.status}`);
    if (!res.ok) {
      if (res.status === 404) {
        renderEmptyPatchState();
      } else if (res.status === 403) {
        patchesList.innerHTML = '<p style="color: var(--risk-veryhigh)">🔒 Access Denied: This patient profile does not belong to your session.</p>';
      } else {
        throw new Error(`HTTP error ${res.status}`);
      }
      return;
    }

    cachedPatches = await res.json();
    console.log("[PATCH FETCH DATA]:", cachedPatches);
    if (cachedPatches.length === 0) {
      renderEmptyPatchState();
    } else {
      renderPatches(cachedPatches);
      populatePatchDropdown(cachedPatches);
    }
  } catch (err) {
    console.error("Failed to load patches:", err);
    patchesList.innerHTML = `<p style="color: var(--risk-veryhigh)">Error loading patches: ${escapeHtml(err.message)}</p>`;
  } finally {
    patchesLoading.classList.add("hidden");
  }
}

function renderPatches(patches) {
  patchesList.innerHTML = "";

  patches.forEach((patch) => {
    const card = document.createElement("div");
    card.className = "patch-item-card";
    card.innerHTML = `
      <div class="patch-info">
        <h3>Patch #${patch.id} - ${escapeHtml(patch.body_location)}</h3>
        <p>${escapeHtml(patch.notes || "No notes")}</p>
      </div>
      <button class="btn btn-secondary btn-sm" onclick="viewPatchHistory(${patch.id}, '${escapeHtml(patch.body_location)}')">
        History
      </button>
    `;
    patchesList.appendChild(card);
  });
}

function renderEmptyPatchState() {
  patchesList.innerHTML = "";
  const card = document.createElement("div");
  card.className = "empty-patch-state";
  card.innerHTML = `
    <div class="empty-patch-icon">🩹</div>
    <h3>No patches recorded yet</h3>
    <p>You don't have any vitiligo patches tracked yet. Add your first patch below to begin tracking progression and treatments.</p>
    <button class="btn btn-primary btn-sm" onclick="document.getElementById('add-patch-box').classList.remove('hidden'); document.getElementById('patch-location-input').focus();">
      <span>+ Add Your First Patch</span>
    </button>
    <p class="empty-patch-tip">💡 <em>Patches are the foundation for tracking treatments, triggers, and progression measurements.</em></p>
  `;
  patchesList.appendChild(card);
}

async function handleAddPatchSubmit(e) {
  e.preventDefault();
  if (!sessionUserId || !activePatientId) {
    alert("Please log in first.");
    return;
  }

  const bodyLocation = patchLocationInput.value.trim();
  const notes = patchNotesInput.value.trim();

  if (!bodyLocation) {
    alert("Please enter a body location for the patch.");
    return;
  }

  addPatchError.classList.add("hidden");
  addPatchSubmitBtn.disabled = true;
  addPatchSubmitBtn.innerHTML = '<div class="spinner"></div> <span>Saving...</span>';

  try {
    const res = await fetch(`${API_BASE}/patches`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        patient_id: activePatientId,
        user_id: sessionUserId,
        body_location: bodyLocation,
        notes: notes,
      }),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
      throw new Error(errData.detail || "Failed to create patch.");
    }

    // Reset form inputs and hide form
    patchLocationInput.value = "";
    patchNotesInput.value = "";
    addPatchBox.classList.add("hidden");

    showToast(`New patch logged for ${bodyLocation}! Taking it one step at a time.`);

    // Refresh patch list for current patient
    await loadPatientPatches(activePatientId);
    // Refresh greeting banner
    loadGreeting(sessionUserId);

  } catch (err) {
    console.error("Add patch error:", err);
    addPatchError.textContent = err.message || "Failed to save patch.";
    addPatchError.classList.remove("hidden");
  } finally {
    addPatchSubmitBtn.disabled = false;
    addPatchSubmitBtn.innerHTML = '<span>Save Patch</span>';
  }
}


function populatePatchDropdown(patches) {
  measurePatchSelect.innerHTML = '<option value="">Select a patch...</option>';
  progressPatchSelect.innerHTML = '<option value="">Select a patch...</option>';
  patches.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = `Patch #${p.id}: ${p.body_location}`;
    measurePatchSelect.appendChild(opt);

    const opt2 = document.createElement("option");
    opt2.value = p.id;
    opt2.textContent = `Patch #${p.id}: ${p.body_location}`;
    progressPatchSelect.appendChild(opt2);
  });
}


async function viewPatchHistory(patchId, location) {
  if (!sessionUserId) return;

  selectedPatchTitle.textContent = `Patch #${patchId} (${location}) - Medical Record`;
  treatmentsList.innerHTML = "<li>Loading treatments...</li>";
  triggersList.innerHTML = "<li>Loading triggers...</li>";
  patchDetailsPanel.classList.remove("hidden");

  // Fetch Treatments & Triggers in parallel with user_id
  try {
    const [treatmentsRes, triggersRes] = await Promise.all([
      fetch(`${API_BASE}/treatments/${patchId}?user_id=${sessionUserId}`),
      fetch(`${API_BASE}/triggers/${patchId}?user_id=${sessionUserId}`)
    ]);

    if (treatmentsRes.ok) {
      const treatments = await treatmentsRes.json();
      treatmentsList.innerHTML = treatments.map(t =>
        `<li><strong>${escapeHtml(t.treatment_type)}</strong> (${escapeHtml(t.dosage || "N/A")}, ${escapeHtml(t.frequency || "N/A")}) — Started: ${t.start_date}</li>`
      ).join("");
    } else if (treatmentsRes.status === 403) {
      treatmentsList.innerHTML = "<li style='color:var(--risk-veryhigh)'>🔒 Access Denied: Unauthorized access to this patch's treatments.</li>";
    } else {
      treatmentsList.innerHTML = "<li>No treatment history recorded for this patch.</li>";
    }

    if (triggersRes.ok) {
      const triggers = await triggersRes.json();
      triggersList.innerHTML = triggers.map(tr =>
        `<li><strong>${escapeHtml(tr.trigger_name)}</strong> (Severity: ${tr.severity}) — Logged: ${tr.logged_date}</li>`
      ).join("");
    } else if (triggersRes.status === 403) {
      triggersList.innerHTML = "<li style='color:var(--risk-veryhigh)'>🔒 Access Denied: Unauthorized access to this patch's triggers.</li>";
    } else {
      triggersList.innerHTML = "<li>No triggers logged for this patch.</li>";
    }

  } catch (err) {
    console.error("Failed to load patch history details:", err);
  }
}


// ─── PHOTO MEASUREMENT CV MODULE ─────────────────────────────────────────────

async function handleMeasurementUpload(e) {
  e.preventDefault();
  if (!sessionUserId) {
    alert("Please log in first.");
    return;
  }

  const patchId = measurePatchSelect.value;
  const file = measureFileInput.files[0];
  const notes = measureNotesInput.value.trim();

  if (!patchId || !file) {
    alert("Please select a patch and choose an image file.");
    return;
  }

  measureSubmitBtn.disabled = true;
  measureSubmitBtn.innerHTML = '<div class="spinner"></div> <span>Segmenting...</span>';
  measurementResult.classList.add("hidden");

  const formData = new FormData();
  formData.append("patch_id", patchId);
  formData.append("user_id", sessionUserId);
  formData.append("notes", notes);
  formData.append("image", file);

  try {
    const res = await fetch(`${API_BASE}/measurements`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
      throw new Error(errData.detail || "CV measurement failed.");
    }

    const data = await res.json();
    resultAreaVal.textContent = data.area_pixels.toLocaleString();
    resultNoteText.textContent = `Patch #${data.patch_id} measurement recorded successfully.`;
    
    if (data.debug_image_path) {
      const relDebugPath = data.debug_image_path.startsWith('/') ? data.debug_image_path : '/' + data.debug_image_path;
      resultDebugImg.src = `${SERVER_BASE}${relDebugPath}`;
      resultDebugContainer.classList.remove("hidden");
    } else {
      resultDebugContainer.classList.add("hidden");
    }

    measurementResult.classList.remove("hidden");

    showToast(`Photo measurement logged for Patch #${data.patch_id}! Your history is safely stored.`);

    // Reset file input
    measureFileInput.value = "";
    fileNameDisplay.textContent = "";
    measureNotesInput.value = "";

  } catch (err) {
    console.error("Measurement upload error:", err);
    alert(`Measurement failed: ${err.message}`);
  } finally {
    measureSubmitBtn.disabled = false;
    measureSubmitBtn.innerHTML = '<span>Run CV Segmentation</span>';
  }
}


// ─── RAG CHAT ASSISTANT MODULE ────────────────────────────────────────────────

async function handleChatSubmit(e) {
  e.preventDefault();
  if (!sessionUserId) {
    alert("Please log in first to use the assistant.");
    return;
  }

  const question = chatInput.value.trim();
  if (!question) return;

  // Append user bubble
  appendChatBubble("user", question);
  chatInput.value = "";
  chatSendBtn.disabled = true;

  // Append temporary loading bubble
  const loadingBubble = appendChatBubble("bot", "Searching vector store and generating grounded answer...", true);

  try {
    const res = await fetch(`${API_BASE}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        patient_id: activePatientId,
        user_id: sessionUserId,
        question: question,
      }),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
      throw new Error(errData.detail || `API error ${res.status}`);
    }

    const data = await res.json();

    // Remove loading bubble
    loadingBubble.remove();

    // Append bot response bubble with citations
    appendChatBubble("bot", data.answer, false, data.cited_sources);

  } catch (err) {
    console.error("Chat error:", err);
    loadingBubble.remove();
    appendChatBubble("bot", `Sorry, I encountered an error answering your question: ${err.message}`);
  } finally {
    chatSendBtn.disabled = false;
  }
}

function appendChatBubble(sender, text, isLoading = false, citedSources = []) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${sender === "user" ? "user-bubble" : "bot-bubble"}`;

  const header = document.createElement("div");
  header.className = "bubble-header";
  header.textContent = sender === "user" ? "You" : "Vitiligo Companion";
  bubble.appendChild(header);

  const content = document.createElement("div");
  content.className = "bubble-content";
  content.innerHTML = sender === "user" ? escapeHtml(text).replace(/\n/g, "<br>") : renderMarkdown(text);
  bubble.appendChild(content);

  if (citedSources && citedSources.length > 0) {
    const sourcesRow = document.createElement("div");
    sourcesRow.className = "cited-sources-row";
    sourcesRow.innerHTML = '<span style="font-size:0.75rem; color:var(--text-muted)">Cited Sources:</span> ' +
      citedSources.map(s => `<span class="source-chip">📄 ${escapeHtml(s)}</span>`).join(" ");
    bubble.appendChild(sourcesRow);
  }

  chatMessages.appendChild(bubble);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return bubble;
}


// ─── PROGRESS SUMMARY MODULE ───────────────────────────────────────────────

async function loadProgressSummary(patchId) {
  if (!sessionUserId || !patchId) return;

  progressLoading.classList.remove("hidden");
  progressDisplay.classList.add("hidden");

  try {
    const [summaryRes, measurementsRes] = await Promise.all([
      fetch(`${API_BASE}/progress-summary/${patchId}?user_id=${sessionUserId}`),
      fetch(`${API_BASE}/patches/${patchId}?user_id=${sessionUserId}`).then(() =>
        fetch(`${API_BASE}/measurements?patch_id=${patchId}&user_id=${sessionUserId}`).catch(() => null)
      ).catch(() => null)
    ]);

    if (!summaryRes.ok) {
      throw new Error(`HTTP error ${summaryRes.status}`);
    }
    const summaryData = await summaryRes.json();

    // Also fetch measurements list directly if measurementsRes endpoint isn't present or call fallback
    let measurementsList = [];
    try {
      const mRes = await fetch(`${API_BASE}/measurements/${patchId}?user_id=${sessionUserId}`);
      if (mRes.ok) measurementsList = await mRes.json();
    } catch (_) {}

    renderProgressSummary(summaryData, measurementsList);
  } catch (err) {
    console.error("Failed to load progress summary:", err);
    progressSummaryText.textContent = `Error loading progress summary: ${escapeHtml(err.message)}`;
    progressDisplay.classList.remove("hidden");
  } finally {
    progressLoading.classList.add("hidden");
  }
}

function renderProgressSummary(data, measurementsList = []) {
  progressDisplay.classList.remove("hidden");
  progressSummaryText.textContent = data.summary;
  progressMeasurementCount.textContent = `${data.measurement_count} measurement${data.measurement_count === 1 ? '' : 's'}`;

  const statusMap = {
    improving: { label: "IMPROVING", class: "risk-low" },
    stable: { label: "STABLE", class: "risk-moderate" },
    worsening: { label: "EXPANDING", class: "risk-high" }
  };
  const config = statusMap[data.status] || { label: data.status.toUpperCase(), class: "risk-pill" };

  progressStatusPill.className = `risk-pill ${config.class}`;
  progressStatusPill.textContent = config.label;

  // Render measurements thumbnail history if present
  if (measurementsList && measurementsList.length > 0) {
    // Sort chronological (oldest first) to find baseline area
    const sortedChronological = [...measurementsList].sort((a, b) => {
      return (a.measured_at || '').localeCompare(b.measured_at || '') || (a.id - b.id);
    });
    const baselineArea = sortedChronological[0].area_sq_cm;

    progressMeasurementsHistory.innerHTML = measurementsList.map((m, idx) => {
      const relImgPath = m.image_path ? (m.image_path.startsWith('/') ? m.image_path : '/' + m.image_path) : '';
      const imgSrc = relImgPath ? `${SERVER_BASE}${relImgPath}` : '';
      
      let debugSrc = '';
      if (relImgPath) {
        const dotIdx = relImgPath.lastIndexOf('.');
        if (dotIdx !== -1) {
          const relDebugPath = relImgPath.substring(0, dotIdx) + '_debug' + relImgPath.substring(dotIdx);
          debugSrc = `${SERVER_BASE}${relDebugPath}`;
        }
      }
      const dateStr = m.measured_at ? m.measured_at.substring(0, 10) : '';

      // Calculate percentage change relative to baseline (first measurement)
      let areaLabel = "Baseline";
      if (m.id !== sortedChronological[0].id && baselineArea > 0) {
        const diffPercent = ((m.area_sq_cm - baselineArea) / baselineArea) * 100.0;
        if (Math.abs(diffPercent) < 0.1) {
          areaLabel = "Same size";
        } else if (diffPercent < 0) {
          areaLabel = `${Math.abs(diffPercent).toFixed(1)}% smaller`;
        } else {
          areaLabel = `${diffPercent.toFixed(1)}% larger`;
        }
      }

      return `
        <div class="measurement-thumb-card">
          <div class="thumb-images-group">
            ${imgSrc ? `<div class="thumb-img-wrapper"><img src="${escapeHtml(imgSrc)}" alt="Original patch photo" class="patch-thumb-img" title="Original photo" onclick="window.open('${escapeHtml(imgSrc)}', '_blank')"><span class="thumb-img-label">Photo</span></div>` : '<div class="patch-thumb-placeholder">No photo</div>'}
            ${debugSrc ? `<div class="thumb-img-wrapper"><img src="${escapeHtml(debugSrc)}" alt="Debug segmentation overlay" class="patch-thumb-img debug-thumb-img" title="Green overlay = Detected patch" onerror="this.parentElement.style.display='none'" onclick="window.open('${escapeHtml(debugSrc)}', '_blank')"><span class="thumb-img-label debug-label">Debug Overlay</span></div>` : ''}
          </div>
          <div class="thumb-info">
            <span class="thumb-area">${areaLabel}</span>
            <span class="thumb-date">${escapeHtml(dateStr)}</span>
          </div>
        </div>
      `;
    }).join("");
  } else {
    progressMeasurementsHistory.innerHTML = "";
  }
}


// ─── PERSONAL JOURNAL MODULE ──────────────────────────────────────────────────

async function handleJournalSubmit(e) {
  e.preventDefault();
  if (!sessionUserId || !activePatientId) {
    alert("Please log in first.");
    return;
  }

  const entryText = journalTextInput.value.trim();
  const selectedMoodEl = document.querySelector('input[name="mood_score"]:checked');
  const moodScore = selectedMoodEl ? parseInt(selectedMoodEl.value, 10) : 3;

  if (!entryText) {
    alert("Please enter your reflection or journal note.");
    return;
  }

  journalSubmitBtn.disabled = true;
  journalSubmitBtn.innerHTML = '<div class="spinner"></div> <span>Saving...</span>';

  try {
    const res = await fetch(`${API_BASE}/journal`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        patient_id: activePatientId,
        user_id: sessionUserId,
        entry_text: entryText,
        mood_score: moodScore,
      }),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
      throw new Error(errData.detail || "Failed to log journal entry.");
    }

    const data = await res.json();
    if (data.motivational_quote) {
      journalQuoteText.textContent = data.motivational_quote;
      journalQuoteBox.classList.remove("hidden");
    }

    journalTextInput.value = "";
    // Reset mood to 3
    const mood3El = document.querySelector('input[name="mood_score"][value="3"]');
    if (mood3El) mood3El.checked = true;

    await loadJournalEntries(activePatientId);

  } catch (err) {
    console.error("Journal entry submit error:", err);
    alert(`Journal submission failed: ${err.message}`);
  } finally {
    journalSubmitBtn.disabled = false;
    journalSubmitBtn.innerHTML = '<span>Log Journal Entry</span>';
  }
}

async function loadJournalEntries(patientId) {
  if (!sessionUserId || !patientId) return;

  journalLoading.classList.remove("hidden");

  try {
    const res = await fetch(`${API_BASE}/journal/${patientId}?user_id=${sessionUserId}`);
    if (!res.ok) {
      // Non-fatal: show friendly empty state instead of an error string
      console.warn(`Journal fetch returned HTTP ${res.status} — showing empty state.`);
      journalEntriesList.innerHTML = `<p class="text-muted journal-empty-state">No journal entries yet — log your first mood above! 🌱</p>`;
      return;
    }
    const data = await res.json();
    renderJournalSection(data);
  } catch (err) {
    console.error("Failed to load journal entries:", err);
    journalEntriesList.innerHTML = `<p class="text-muted journal-empty-state">No journal entries yet — log your first mood above! 🌱</p>`;
  } finally {
    journalLoading.classList.add("hidden");
  }
}

function renderJournalSection(data) {
  if (!data.entries || data.entries.length === 0) {
    journalEntriesList.innerHTML = '<p class="text-muted journal-empty-state">No journal entries yet — log your first mood above! 🌱</p>';
    return;
  }

  const moodEmojis = { 1: "😔", 2: "😕", 3: "😐", 4: "🙂", 5: "😊" };

  journalEntriesList.innerHTML = data.entries.map(entry => {
    const emoji = moodEmojis[entry.mood_score] || "😐";
    const formattedDate = entry.created_at ? entry.created_at.replace("T", " ").substring(0, 16) : "Just now";
    return `
      <div class="journal-entry-card">
        <div class="journal-entry-header">
          <span>${emoji} Mood: ${entry.mood_score}/5</span>
          <span>${escapeHtml(formattedDate)}</span>
        </div>
        <div class="journal-entry-text">${escapeHtml(entry.entry_text)}</div>
      </div>
    `;
  }).join("");
}
