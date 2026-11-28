/**
 * Progressive enhancement bridge connecting TaxVoice AI Stitch pages to FastAPI.
 */
(() => {
  const page = window.location.pathname.split("/").pop() || "index.html";
  const formatINR = (n) => `₹${Number(n || 0).toLocaleString("en-IN")}`;

  function showToast(el, message, isError = false) {
    if (!el) return;
    el.textContent = message;
    el.classList.remove("hidden", "text-success", "text-light-error");
    el.classList.add(isError ? "text-light-error" : "text-success");
  }

  // ---------------- VOICE ASSISTANT ----------------
  if (page === "voice.html") {
    const transcriptList = document.getElementById("transcript-list");
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    let recognition = null;
    let speechEnabled = "speechSynthesis" in window;
    let pendingUpdates = null;

    if (transcriptList && !document.getElementById("voice-text-form")) {
      const form = document.createElement("form");
      form.id = "voice-text-form";
      form.className = "mt-3 pt-4 border-t border-light-outline-variant/50 flex flex-col sm:flex-row gap-2";
      form.innerHTML = `
        <input id="voice-text-input" type="text" placeholder="Type or dictate via Wispr Flow (e.g., 'My annual salary is 20 lakh')..." class="flex-1 px-4 py-2.5 rounded-full bg-light-surface-container-low border border-light-outline-variant text-body-md focus:outline-none focus:border-light-secondary">
        <div class="flex gap-2">
          <button type="button" id="browser-mic-btn" class="px-4 py-2.5 rounded-full bg-light-surface-container border border-light-outline-variant text-label-md font-label hover:border-light-secondary">${SpeechRec ? "Speak" : "Mic N/A"}</button>
          <button type="submit" class="px-5 py-2.5 rounded-full bg-light-secondary text-light-on-secondary text-label-md font-label hover:bg-light-primary transition-colors">Send</button>
        </div>
      `;
      transcriptList.parentElement.appendChild(form);

      const confirmBox = document.createElement("div");
      confirmBox.id = "voice-confirm-box";
      confirmBox.className = "hidden mt-3 p-4 rounded-xl bg-accent-soft border border-light-secondary/40 flex flex-col gap-3";
      transcriptList.parentElement.appendChild(confirmBox);

      const followUpBox = document.createElement("div");
      followUpBox.id = "voice-followup-box";
      followUpBox.className = "hidden mt-2 flex flex-wrap gap-2";
      transcriptList.parentElement.appendChild(followUpBox);

      async function sendTranscript(text) {
        if (!text.trim()) return;
        const userBubble = document.createElement("div");
        userBubble.className = "self-end max-w-md bg-light-primary text-light-on-primary rounded-lg rounded-br-sm px-4 py-3";
        userBubble.innerHTML = `<p class="font-body text-body-md"></p>`;
        userBubble.querySelector("p").textContent = text;
        transcriptList.appendChild(userBubble);

        if (typeof window.setVoiceState === "function") window.setVoiceState("processing");
        try {
          const res = await window.TaxVoiceAPI.queryVoice(text);
          const aiBubble = document.createElement("div");
          aiBubble.className = "self-start max-w-lg bg-light-surface-container-low border border-light-outline-variant/50 rounded-lg rounded-bl-sm p-4";
          aiBubble.innerHTML = `<p class="font-body text-body-md text-light-on-surface"></p>`;
          aiBubble.querySelector("p").textContent = res.reply;
          transcriptList.appendChild(aiBubble);

          if (speechEnabled && window.speechSynthesis) {
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(res.reply);
            utter.lang = document.getElementById("voice-lang")?.value || "en-IN";
            utter.onstart = () => window.setVoiceState?.("speaking");
            utter.onend = () => { if (!requestPending && !recognitionActive) window.setVoiceState?.("ready"); };
            utter.onerror = () => { if (!requestPending && !recognitionActive) window.setVoiceState?.("ready"); };
            try { window.speechSynthesis.speak(utter); } catch (_) { /* written reply remains available */ }
          }

          if (res.requires_confirmation && res.extracted_updates && Object.keys(res.extracted_updates).length) {
            pendingUpdates = res.extracted_updates;
            const summary = Object.entries(pendingUpdates)
              .map(([k, v]) => `${k.replace(/_/g, " ")}: ${formatINR(v)}`)
              .join(" • ");
            confirmBox.innerHTML = `
              <p class="font-label text-label-md text-light-on-surface">Confirm extracted values before saving: <span class="font-mono">${summary}</span></p>
              <div class="flex gap-2">
                <button type="button" id="confirm-voice-save" class="px-4 py-2 rounded-full bg-light-secondary text-light-on-secondary text-label-md font-label">Confirm &amp; Save</button>
                <button type="button" id="discard-voice-save" class="px-4 py-2 rounded-full bg-light-surface border border-light-outline-variant text-label-md font-label">Discard</button>
              </div>
            `;
            confirmBox.classList.remove("hidden");
            document.getElementById("confirm-voice-save").onclick = async () => {
              const profile = await window.TaxVoiceAPI.getProfile();
              for (const k of ["gross_salary", "basic_salary", "hra_received", "rent_paid", "is_metro", "other_income"]) {
                if (pendingUpdates[k] != null) profile.income[k] = pendingUpdates[k];
              }
              for (const k of ["section_80c", "section_80d", "section_80ccd_1b", "home_loan_interest"]) {
                if (pendingUpdates[k] != null) profile.deductions[k] = pendingUpdates[k];
              }
              for (const k of ["tds_paid", "age_bracket", "is_resident_individual", "financial_year", "assessment_year"]) {
                if (pendingUpdates[k] != null) profile[k] = pendingUpdates[k];
              }
              await window.TaxVoiceAPI.updateProfile(profile);
              confirmBox.innerHTML = `<p class="font-label text-label-md text-success">Saved to your Financial Profile.</p>`;
              pendingUpdates = null;
            };
            document.getElementById("discard-voice-save").onclick = () => {
              pendingUpdates = null;
              confirmBox.classList.add("hidden");
            };
          }

          if (Array.isArray(res.follow_up_questions) && res.follow_up_questions.length) {
            followUpBox.innerHTML = "";
            res.follow_up_questions.forEach((q) => {
              const btn = document.createElement("button");
              btn.type = "button";
              btn.className = "px-3 py-1.5 rounded-full bg-light-surface border border-light-outline-variant text-label-sm font-label hover:border-light-secondary";
              btn.textContent = q;
              btn.onclick = () => submitVoiceInput(q);
              followUpBox.appendChild(btn);
            });
            followUpBox.classList.remove("hidden");
          }
        } catch (err) {
          const errBubble = document.createElement("div");
          errBubble.className = "self-start max-w-lg bg-light-error-container text-light-on-error-container rounded-lg p-3 text-body-sm";
          errBubble.textContent = err.message;
          transcriptList.appendChild(errBubble);
          window.setVoiceState?.("error");
          return false;
        }
        return true;
      }

      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const input = document.getElementById("voice-text-input");
        const val = input.value.trim();
        if (!val || requestPending) return;
        submitVoiceInput(val);
      });

      const micBtn = document.getElementById("browser-mic-btn");
      const mainMicBtn = document.getElementById("main-mic-btn");
      const textInput = document.getElementById("voice-text-input");
      let recognitionActive = false;
      let requestPending = false;

      async function submitVoiceInput(value) {
        const transcript = String(value || "").trim();
        if (!transcript || requestPending) return;
        requestPending = true;
        if (mainMicBtn) mainMicBtn.disabled = true;
        if (micBtn) micBtn.disabled = true;
        try {
          const ok = await sendTranscript(transcript);
          if (ok && textInput.value.trim() === transcript) textInput.value = "";
          if (ok && !window.speechSynthesis?.speaking) window.setVoiceState?.("ready");
        } finally {
          requestPending = false;
          if (mainMicBtn) mainMicBtn.disabled = false;
          if (micBtn) micBtn.disabled = false;
        }
      }

      let recognitionTimer;
      if (SpeechRec) {
        recognition = new SpeechRec();
        recognition.interimResults = false;
        recognition.continuous = false;
        recognition.onstart = () => { if (recognitionActive) window.setVoiceState?.("listening"); };
        recognition.onresult = (event) => {
          const spoken = event.results?.[0]?.[0]?.transcript?.trim();
          if (spoken) {
            if (textInput) textInput.value = spoken;
            submitVoiceInput(spoken);
          }
        };
        recognition.onerror = (event) => {
          clearTimeout(recognitionTimer);
          recognitionActive = false;
          if (typeof window.setVoiceState === "function") window.setVoiceState("error");
          const message = event.error === "not-allowed"
            ? "Microphone permission was denied. Allow microphone access and try again."
            : event.error === "no-speech"
              ? "No speech detected. Please try again."
              : `Speech recognition failed: ${event.error || "unknown error"}.`;
          const errorBubble = document.createElement("div");
          errorBubble.className = "self-start max-w-lg bg-light-error-container text-light-on-error-container rounded-lg p-3 text-body-sm";
          errorBubble.textContent = message;
          transcriptList.appendChild(errorBubble);
        };
        recognition.onend = () => {
          clearTimeout(recognitionTimer);
          recognitionActive = false;
          if (typeof window.setVoiceState === "function" && !requestPending) {
            window.setVoiceState("ready");
          }
        };
      }

      function startBrowserRecognition() {
        if (!recognition) {
          const message = "Live microphone recognition is unavailable in this browser. Use the text box or Wispr Flow, then press Send.";
          const errorBubble = document.createElement("div");
          errorBubble.className = "self-start max-w-lg bg-light-error-container text-light-on-error-container rounded-lg p-3 text-body-sm";
          errorBubble.textContent = message;
          transcriptList.appendChild(errorBubble);
          return;
        }
        if (recognitionActive || requestPending) return;
        try {
          recognition.lang = document.getElementById("voice-lang")?.value || "en-IN";
          recognitionActive = true;
          window.speechSynthesis?.cancel();
          window.setVoiceState?.("starting");
          recognition.start();
          recognitionTimer = setTimeout(() => { if (recognitionActive) { recognitionActive = false; recognition.abort(); window.setVoiceState?.("error"); } }, 20000);
        } catch (error) {
          recognitionActive = false;
          window.setVoiceState?.("error");
          const errorBubble = document.createElement("div");
          errorBubble.className = "self-start max-w-lg bg-light-error-container text-light-on-error-container rounded-lg p-3 text-body-sm";
          errorBubble.textContent = `Could not start microphone: ${error.message}`;
          transcriptList.appendChild(errorBubble);
        }
      }

      if (micBtn) {
        if (recognition) {
          micBtn.onclick = startBrowserRecognition;
        } else {
          micBtn.disabled = true;
          micBtn.title = "Browser SpeechRecognition not supported; use text input or Wispr Flow dictation.";
        }
      }

      // The large hero microphone was previously only cycling decorative UI states.
      // It now submits dictated text or starts actual browser speech recognition.
      if (mainMicBtn) {
        mainMicBtn.removeAttribute("onclick");
        mainMicBtn.setAttribute("aria-label", "Speak or submit dictated tax question");
        mainMicBtn.title = "Click to speak, or submit text already dictated into the input";
        mainMicBtn.onclick = () => {
          if (recognitionActive && recognition) {
            try { recognition.stop(); } catch (_) {}
            recognitionActive = false;
            if (typeof window.setVoiceState === "function") window.setVoiceState("ready");
            return;
          }
          const dictatedText = textInput?.value?.trim();
          if (dictatedText) {
            const value = dictatedText;
            submitVoiceInput(value);
          } else {
            startBrowserRecognition();
          }
        };
      }

      window.runSuggestedCommand = (cmd) => submitVoiceInput(cmd);
      if (typeof window.setVoiceState === "function") window.setVoiceState("ready");

      // Sync microphone permission badge with actual browser permission state
      const permText = document.getElementById("mic-perm-text");
      if (permText && navigator.permissions && navigator.permissions.query) {
        navigator.permissions
          .query({ name: "microphone" })
          .then((status) => {
            const render = () => {
              if (status.state === "granted") permText.textContent = "Microphone permission granted";
              else if (status.state === "denied") permText.textContent = "Microphone permission denied";
              else permText.textContent = "Microphone permission prompt";
            };
            render();
            status.onchange = render;
          })
          .catch(() => {});
      }
    }
  }

  // ---------------- DOCUMENT CENTER ----------------
  if (page === "documents.html") {
    let activeDocId = null;
    const docListEl = document.getElementById("doc-list");
    const feedbackEl = document.getElementById("upload-feedback");
    const saveToastEl = document.getElementById("save-toast");

    async function refreshDocuments() {
      if (!docListEl) return;
      try {
        const data = await window.TaxVoiceAPI.getDocuments();
        docListEl.innerHTML = "";
        (data.documents || []).forEach((doc, idx) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "text-left p-4 rounded-lg border border-light-outline-variant/60 hover:border-light-secondary flex items-center justify-between gap-3";
          const isVerified = doc.status === "Verified";
          btn.innerHTML = `
            <div class="flex flex-col gap-0.5 min-w-0">
              <span class="font-title text-title-md text-light-on-surface truncate"></span>
              <span class="font-body text-body-sm text-light-outline truncate"></span>
            </div>
            <span class="shrink-0 px-3 py-1 rounded-full ${isVerified ? "bg-success-container text-on-success-container" : "bg-warning-container text-on-warning-container"} text-label-sm font-label"></span>
          `;
          btn.querySelector(".font-title").textContent = doc.title;
          btn.querySelector(".font-body").textContent = doc.issuer || "Uploaded PDF";
          btn.querySelector(".shrink-0").textContent = doc.status;
          btn.onclick = () => selectUploadedDoc(doc);
          docListEl.appendChild(btn);
          if (idx === 0 && !activeDocId) selectUploadedDoc(doc);
        });
      } catch (err) {
        showToast(feedbackEl, `Unable to load documents: ${err.message}`, true);
      }
    }

    function selectUploadedDoc(doc) {
      activeDocId = doc.id;
      const f = doc.extracted_fields || {};
      const titleEl = document.getElementById("review-doc-title");
      const pillEl = document.getElementById("review-status-pill");
      if (titleEl) titleEl.textContent = doc.title;
      if (pillEl) pillEl.textContent = doc.status;
      if (document.getElementById("field-issuer")) document.getElementById("field-issuer").value = doc.issuer || "";
      if (document.getElementById("field-amount")) document.getElementById("field-amount").value = f.gross_salary_inr ?? f.claimed_amount_inr ?? 0;
      if (document.getElementById("field-section")) document.getElementById("field-section").value = f.tds_deducted_inr ?? 0;
    }

    window.simulateUpload = async (input) => {
      const file = input?.files?.[0];
      if (!file) {
        showToast(feedbackEl, "Please select a PDF file (.pdf, max 5 MB) to upload.", true);
        return;
      }
      showToast(feedbackEl, `Uploading and extracting "${file.name}"...`, false);
      try {
        const doc = await window.TaxVoiceAPI.uploadDocument(file);
        activeDocId = doc.id;
        selectUploadedDoc(doc);
        await refreshDocuments();
        const warn = doc.warnings?.length ? ` Note: ${doc.warnings[0]}` : "";
        showToast(feedbackEl, `Extracted "${file.name}". Please review & confirm.${warn}`, false);
      } catch (err) {
        showToast(feedbackEl, err.message, true);
      }
    };

    window.saveDocReview = async (e) => {
      e.preventDefault();
      if (!activeDocId) return;
      const issuer = document.getElementById("field-issuer")?.value || "Verified Employer";
      const gross = Number(String(document.getElementById("field-amount")?.value || "0").replace(/[^\d.]/g, "")) || 0;
      const tds = Number(String(document.getElementById("field-section")?.value || "0").replace(/[^\d.]/g, "")) || 0;
      try {
        await window.TaxVoiceAPI.confirmDocument(activeDocId, {
          issuer,
          gross_salary_inr: gross,
          tds_deducted_inr: tds,
          apply_to_profile: true,
        });
        showToast(saveToastEl, "Confirmed & saved to Financial Profile.", false);
        await refreshDocuments();
      } catch (err) {
        showToast(saveToastEl, err.message, true);
      }
    };

    refreshDocuments();
  }

  // ---------------- REPORT PAGE PDF EXPORT ----------------
  if (page === "report.html") {
    window.triggerPdfExport = () => {
      const statusEl = document.getElementById("pdf-status");
      if (statusEl) {
        statusEl.textContent = "Generating downloadable PDF report...";
        statusEl.classList.remove("hidden");
      }
      window.location.href = window.TaxVoiceAPI.getReportPdfUrl();
    };
  }

  // ---------------- SETTINGS PRIVACY CONTROLS ----------------
  if (page === "settings.html") {
    window.confirmDeleteDocs = async () => {
      await window.TaxVoiceAPI.clearDocuments();
      const btn = document.getElementById("delete-docs-btn");
      if (btn) btn.textContent = "All session documents deleted";
    };
  }
})();
