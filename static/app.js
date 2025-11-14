this is style.css       and         
  document.addEventListener("DOMContentLoaded", () => {
    const fileInput = document.getElementById("resume_files");
    const dropZone = document.getElementById("drop_zone");
    const browseBtn = document.getElementById("browse_btn");
    const fileCountText = document.getElementById("file_count_text");
    const fileListDropdown = document.getElementById("file_list_dropdown");
    const jdParagraphDiv = document.getElementById("paragraph_jd_div");
    const jdFormDiv = document.getElementById("form_jd_div");
    const shortlistBtn = document.getElementById("shortlist_btn");
    const resetBtn = document.getElementById("reset_btn");
    const resultsSection = document.getElementById("results_section");
    const resultsContainer = document.getElementById("results_container");
    const downloadAllBtn = document.getElementById("download_all_btn");
    const toastContainer = document.getElementById("toast_container");
    const steps = document.querySelectorAll('.step');
    const heroGetStarted = document.getElementById('hero_get_started');
    const headerEl = document.querySelector('.header-container');

    let uploadedFiles = []; // expected shape after upload: [{ name: 'abc.pdf', size: 12345, ... }, ...]
    let clientSelectedFiles = []; // File objects before uploading

    /* Helper: show toast */
    function showToast(message, type = "info", timeout = 3500) {
      const t = document.createElement("div");
      t.className = `toast ${type}`;
      t.setAttribute('role', 'alert');
      t.innerHTML = `<strong style="margin-right:8px">${type === 'error' ? 'Error' : type === 'success' ? 'Success' : 'Info'}</strong><div style="flex:1">${message}</div>`;
      toastContainer.appendChild(t);
      setTimeout(() => { t.style.transform = "translateY(8px)"; t.style.opacity = "0"; t.addEventListener('transitionend', () => t.remove()); }, timeout);
      requestAnimationFrame(() => {
        t.style.opacity = "1";
        t.style.transform = "translateY(0)";
        t.style.transition = "all 0.28s ease";
      });
    }

    /* Utility: format bytes */
    function formatBytes(bytes) {
      if (!bytes && bytes !== 0) return '';
      if (bytes === 0) return '0 B';
      const k = 1024;
      const sizes = ['B', 'KB', 'MB', 'GB'];
      const i = Math.floor(Math.log(bytes) / Math.log(k));
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    /* Update step indicator convenience */
    function setStep(n) {
      steps.forEach((s, i) => s.classList.toggle('active', (i + 1) === n));
    }

    /* FILE UPLOAD HANDLING (client selection) */
    dropZone.addEventListener("click", () => fileInput.click());
    browseBtn.addEventListener("click", () => fileInput.click());

    // keyboard activation on drop zone
    dropZone.addEventListener("keydown", (e) => { if (e.key === 'Enter' || e.key === ' ') fileInput.click(); });

    dropZone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropZone.classList.add('dragover');
    });
    dropZone.addEventListener("dragleave", () => {
      dropZone.classList.remove('dragover');
    });
    dropZone.addEventListener("drop", async (e) => {
      e.preventDefault();
      dropZone.classList.remove('dragover');
      const dtFiles = Array.from(e.dataTransfer.files || []);
      if (dtFiles.length) {
        // add to clientSelectedFiles (dedupe by name+size)
        dtFiles.forEach(f => {
          const exists = clientSelectedFiles.some(cf => cf.name === f.name && cf.size === f.size);
          if (!exists) clientSelectedFiles.push(f);
        });
        updateClientFileDisplay();
      }
    });

    fileInput.addEventListener("change", () => {
      const chosen = Array.from(fileInput.files || []);
      chosen.forEach(f => {
        const exists = clientSelectedFiles.some(cf => cf.name === f.name && cf.size === f.size);
        if (!exists) clientSelectedFiles.push(f);
      });
      updateClientFileDisplay();
      fileInput.value = "";
    });

    /* Client-side display for files before upload */
    function updateClientFileDisplay() {
      if (clientSelectedFiles.length === 0 && uploadedFiles.length === 0) {
        fileCountText.textContent = "No files uploaded";
        fileListDropdown.innerHTML = "";
        return;
      }

      const merged = [...uploadedFiles.map(f => ({...f, _server: true})), ...clientSelectedFiles.map(f => ({ name: f.name, size: f.size, _server: false }))];

      fileCountText.textContent = `${merged.length} file(s) selected`;
      fileListDropdown.innerHTML = merged.map((f, idx) => {
        const sizeText = f.size ? `<span class="file-meta">${formatBytes(f.size)}</span>` : '';
        const origin = f._server ? `<small class="muted">saved</small>` : `<small class="muted">pending</small>`;
        return `
          <div class="file-row" data-idx="${idx}">
            <div class="file-info">📄 ${escapeHtml(f.name)} ${sizeText}</div>
            <div style="display:flex;gap:8px;align-items:center">
              ${origin}
              <button class="remove-file" data-name="${escapeHtml(f.name)}" aria-label="Remove ${escapeHtml(f.name)}">✖</button>
            </div>
          </div>`;
      }).join("");
      // wire remove buttons
      fileListDropdown.querySelectorAll('.remove-file').forEach(btn => {
        btn.addEventListener('click', (e) => {
          const nm = btn.getAttribute('data-name');
          const idxClient = clientSelectedFiles.findIndex(c => c.name === nm);
          if (idxClient !== -1) {
            clientSelectedFiles.splice(idxClient, 1);
            updateClientFileDisplay();
            return;
          }
          const idxUploaded = uploadedFiles.findIndex(c => c.name === nm);
          if (idxUploaded !== -1) {
            uploadedFiles.splice(idxUploaded, 1);
            updateClientFileDisplay();
            return;
          }
        });
      });
    }

    /* Escape HTML helper */
    function escapeHtml(str) {
      return ('' + str).replace(/[&<>"']/g, (m) => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[m]));
    }

    /* UPLOAD to server - triggered when user clicks shortlist */
    async function uploadPendingFiles() {
      if (!clientSelectedFiles.length) return true;
      const MAX_SIZE = 10 * 1024 * 1024; // 10MB
      for (const f of clientSelectedFiles) {
        if (f.size > MAX_SIZE) {
          showToast(`${f.name} exceeds 10MB and cannot be uploaded.`, 'error');
          return false;
        }
      }
      const formData = new FormData();
      clientSelectedFiles.forEach(f => formData.append("files", f));
      try {
        const res = await fetch("/upload-resumes/", { method: "POST", body: formData });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          showToast(err.detail || "Failed to upload resumes.", "error");
          return false;
        }
        const data = await res.json();
        uploadedFiles = (data.saved_files || []).map(f => {
          if (typeof f === 'string') return { name: f };
          return f;
        });
        clientSelectedFiles = [];
        updateClientFileDisplay();
        showToast("Files uploaded successfully.", "success");
        setStep(2);
        return true;
      } catch (err) {
        console.error(err);
        showToast("Network error while uploading files.", "error");
        return false;
      }
    }

    /* JD TOGGLE */
    document.querySelectorAll("input[name='jd_input_type']").forEach((radio) => {
      radio.addEventListener("change", () => {
        const isPara = radio.value === "paragraph";
        jdParagraphDiv.classList.toggle('visible', isPara);
        jdFormDiv.classList.toggle('visible', !isPara);
        jdParagraphDiv.style.display = isPara ? 'block' : 'none';
        jdFormDiv.style.display = !isPara ? 'block' : 'none';
        jdParagraphDiv.setAttribute('aria-hidden', (!isPara).toString());
        jdFormDiv.setAttribute('aria-hidden', (isPara).toString());
        setStep(1);
      });
    });

    /* SHORTLIST ACTION */
    shortlistBtn.addEventListener("click", async () => {
      if (uploadedFiles.length === 0 && clientSelectedFiles.length === 0) {
        showToast("Please upload resumes first.", "error");
        return;
      }

      shortlistBtn.disabled = true;
      const originalText = shortlistBtn.innerHTML;
      shortlistBtn.innerHTML = `<span class="spinner" aria-hidden="true"></span> Analyzing...`;

      const uploadedOk = await uploadPendingFiles();
      if (!uploadedOk) {
        shortlistBtn.disabled = false;
        shortlistBtn.innerHTML = originalText;
        return;
      }

      let jdInputType = document.querySelector("input[name='jd_input_type']:checked").value;
      let jdText;

      if (jdInputType === "paragraph") {
        jdText = document.getElementById("jd_text").value.trim();
        if (!jdText) {
          showToast("Please enter the Job Description.", "error");
          shortlistBtn.disabled = false;
          shortlistBtn.innerHTML = originalText;
          return;
        }
      } else {
        const role = document.getElementById("jd_role").value.trim();
        const experience = document.getElementById("jd_experience").value;
        const education = document.getElementById("jd_education").value;
        const skills = document.getElementById("jd_skills").value.trim();

        jdText = `Role: ${role || "Not Specified"}, ` +
              `Minimum Experience: ${experience || "0"} years, ` +
              `Education: ${education || "Any"}, ` +
              `Key Skills: ${skills || "Not Specified"}`;
      }

      const numCandidates = parseInt(document.getElementById("num_candidates").value, 10);
      if (!numCandidates || numCandidates <= 0) {
        showToast("Please enter a valid number of candidates to shortlist.", "error");
        shortlistBtn.disabled = false;
        shortlistBtn.innerHTML = originalText;
        return;
      }

      const formData = new FormData();
      formData.append("jd_text", jdText);
      formData.append("number_of_candidates", numCandidates);
      uploadedFiles.forEach(fileObj => formData.append("file_names", fileObj.name));

      try {
        const res = await fetch("/shortlist/", { method: "POST", body: formData });
        shortlistBtn.disabled = false;
        shortlistBtn.innerHTML = originalText;

        if (res.ok) {
          const resultData = await res.json();
          displayResults(resultData.results || []);
          showToast("Shortlisting completed.", "success");
          setStep(3);
        } else {
          const err = await res.json().catch(() => ({}));
          showToast(err.detail || "Failed to shortlist candidates.", "error");
        }
      } catch (err) {
        console.error(err);
        shortlistBtn.disabled = false;
        shortlistBtn.innerHTML = originalText;
        showToast("Network error while shortlisting.", "error");
      }
    });

    /* DISPLAY RESULTS */
    function displayResults(data) {
      resultsSection.hidden = false;
      if (!data.length) {
        resultsContainer.innerHTML = `<div class="muted">No candidates matched the JD.</div>`;
        downloadAllBtn.hidden = true;
        return;
      }

      resultsContainer.innerHTML = data.map((cand) => {
        const name = cand.name || (cand.file_name || 'Unknown').replace(/\.[^/.]+$/, '');
        const fileName = cand.file_name || (cand.file || '');
        const score = Number(cand.score ?? 0);
        const reasons = cand.reason_for_selection || [];
        const initials = getInitials(name);
        const scoreClass = score >= 70 ? 'high' : score >= 40 ? 'medium' : 'low';
        const reasonsHtml = reasons.map(r => `<li>${escapeHtml(r)}</li>`).join("");

        return `
          <div class="candidate-card" role="listitem">
            <div class="card-head">
              <div class="avatar">${escapeHtml(initials)}</div>
              <div class="candidate-title">
                <div style="display:flex;gap:10px;align-items:center;">
                  <strong>${escapeHtml(name)}</strong>
                  <span class="badge ${scoreClass}">${score}%</span>
                </div>
                <small class="muted">${escapeHtml(cand.summary || cand.title || '')}</small>
              </div>
            </div>

            <div>
              <div class="progress-bar"><div class="progress-fill ${scoreClass}" style="width:${score}%;"></div></div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px;">
                <div class="muted">Score</div>
                <a href="/download-resume/${encodeURIComponent(fileName)}" target="_blank" rel="noopener" aria-label="Download resume ${escapeHtml(fileName)}">📄 View Resume</a>
              </div>
            </div>

            <div>
              <p style="font-weight:600;margin-top:8px;margin-bottom:6px;">Top Reasons:</p>
              <ul class="reasons" data-full='${escapeHtml(JSON.stringify(reasons || []))}'>
                ${reasonsHtml}
              </ul>
              ${reasons.length > 3 ? `<button class="show-more" aria-expanded="false">Show more</button>` : ''}
            </div>
          </div>`;
      }).join("");

      resultsContainer.querySelectorAll('.candidate-card').forEach(card => {
        const btn = card.querySelector('.show-more');
        if (!btn) return;
        const ul = card.querySelector('.reasons');
        const reasons = JSON.parse(ul.getAttribute('data-full') || '[]');
        ul.innerHTML = reasons.slice(0, 3).map(r => `<li>${escapeHtml(r)}</li>`).join("");
        let expanded = false;
        btn.addEventListener('click', (e) => {
          expanded = !expanded;
          btn.textContent = expanded ? 'Show less' : 'Show more';
          btn.setAttribute('aria-expanded', String(expanded));
          ul.innerHTML = (expanded ? reasons : reasons.slice(0, 3)).map(r => `<li>${escapeHtml(r)}</li>`).join("");
        });
      });

      downloadAllBtn.hidden = false;
    }

    /* Helper: initials */
    function getInitials(name) {
      if (!name) return 'U';
      const parts = name.trim().split(/\s+/).filter(Boolean);
      if (parts.length === 1) return parts[0].slice(0,2).toUpperCase();
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }

    /* RESET ALL */
    resetBtn.addEventListener("click", async () => {
      try {
        await fetch("/reset/", { method: "POST" });
      } catch (e) {
        console.warn("Reset backend failed", e);
      }
      uploadedFiles = [];
      clientSelectedFiles = [];
      updateClientFileDisplay();
      resultsSection.hidden = true;
      resultsContainer.innerHTML = "";
      downloadAllBtn.hidden = true;
      document.getElementById("jd_text").value = "";
      document.getElementById("jd_role").value = "";
      document.getElementById("jd_experience").value = "2";
      document.getElementById("jd_education").value = "Any";
      document.getElementById("jd_skills").value = "";
      showToast("Reset complete.", "success");
      setStep(1);
    });

    /* downloadAll */
    downloadAllBtn.addEventListener('click', async () => {
      window.location.href = "/download-all-shortlisted/";
    });

    /* Initial UI setup */
    updateClientFileDisplay();
    setStep(1);

    /* Small UX: disable reset when nothing present */
    const observer = new MutationObserver(() => {
      const hasAny = clientSelectedFiles.length || uploadedFiles.length || !resultsSection.hidden;
      resetBtn.disabled = !hasAny;
    });
    observer.observe(fileListDropdown, { childList: true, subtree: true });
    observer.observe(resultsContainer, { childList: true, subtree: true });

    /* HERO CTA: smooth scroll that accounts for transparent header */
    if (heroGetStarted) {
      heroGetStarted.addEventListener('click', (e) => {
        e.preventDefault();
        const topSection = document.getElementById('top_section');
        if (topSection) {
          const headerHeight = headerEl ? headerEl.offsetHeight : 72;
          const targetY = topSection.getBoundingClientRect().top + window.scrollY - headerHeight - 12;
          window.scrollTo({ top: targetY, behavior: 'smooth' });
        }
        const paraRadio = document.querySelector("input[name='jd_input_type'][value='paragraph']");
        if (paraRadio) {
          paraRadio.checked = true;
          paraRadio.dispatchEvent(new Event('change'));
          setTimeout(() => {
            const jdText = document.getElementById('jd_text');
            if (jdText) jdText.focus();
            const dz = document.getElementById('drop_zone');
            if (dz) dz.focus();
          }, 650);
        }
      });
    }
  });   