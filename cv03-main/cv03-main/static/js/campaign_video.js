/* ═══════════════════════════════════════════════════════════════
   CampusVote – Campaign Video Upload & Playback
   ═══════════════════════════════════════════════════════════════ */

(function () {
  'use strict';

  const ALLOWED_TYPES = ['video/mp4', 'video/quicktime', 'video/webm'];
  const ALLOWED_EXTS  = ['mp4', 'mov', 'webm'];
  const MAX_SIZE_MB   = 50;
  const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

  /* ── Init on DOM ready ─────────────────────────────────────── */
  document.addEventListener('DOMContentLoaded', initCampaignVideoUpload);

  function initCampaignVideoUpload() {
    const input    = document.getElementById('campaignVideoInput');
    const dropzone = document.getElementById('cvDropzone');
    if (!input || !dropzone) return;

    /* Click anywhere on dropzone opens file picker */
    dropzone.addEventListener('click', () => input.click());

    /* File chosen via picker */
    input.addEventListener('change', () => {
      if (input.files && input.files[0]) handleFile(input.files[0]);
    });

    /* Drag-and-drop */
    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('cv-dropzone-over');
    });
    dropzone.addEventListener('dragleave', () => {
      dropzone.classList.remove('cv-dropzone-over');
    });
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('cv-dropzone-over');
      const file = e.dataTransfer.files[0];
      if (file) {
        // Assign to the real input so it submits with the form
        const dt = new DataTransfer();
        dt.items.add(file);
        input.files = dt.files;
        handleFile(file);
      }
    });
  }

  /* ── Validate & preview a chosen file ─────────────────────── */
  function handleFile(file) {
    const feedback = document.getElementById('cvVideoFeedback');
    const preview  = document.getElementById('cvVideoPreview');
    const player   = document.getElementById('cvPreviewPlayer');

    // Extension check
    const ext = file.name.split('.').pop().toLowerCase();
    if (!ALLOWED_EXTS.includes(ext) && !ALLOWED_TYPES.includes(file.type)) {
      showFeedback(feedback, 'error',
        `❌ Invalid format ".${ext}". Please upload an MP4, MOV, or WEBM file.`);
      clearPreview(preview, player);
      return;
    }

    // Size check
    if (file.size > MAX_SIZE_BYTES) {
      const sizeMB = (file.size / 1024 / 1024).toFixed(1);
      showFeedback(feedback, 'error',
        `❌ File is ${sizeMB} MB — exceeds the ${MAX_SIZE_MB} MB limit.`);
      clearPreview(preview, player);
      return;
    }

    // All good — show success feedback and preview
    const sizeMB = (file.size / 1024 / 1024).toFixed(1);
    showFeedback(feedback, 'success',
      `✅ "${file.name}" (${sizeMB} MB) — ready to upload.`);

    const url = URL.createObjectURL(file);
    player.src = url;
    preview.style.display = 'flex';

    // Revoke old object URL when player loads new source
    player.onloadedmetadata = () => {
      const dur = formatDuration(player.duration);
      showFeedback(feedback, 'success',
        `✅ "${file.name}" · ${sizeMB} MB · ${dur} — ready to upload.`);
    };
  }

  /* ── Remove selected video ─────────────────────────────────── */
  window.removeCampaignVideo = function () {
    const input    = document.getElementById('campaignVideoInput');
    const feedback = document.getElementById('cvVideoFeedback');
    const preview  = document.getElementById('cvVideoPreview');
    const player   = document.getElementById('cvPreviewPlayer');

    if (input) {
      // Clear the file input
      input.value = '';
      try {
        const dt = new DataTransfer();
        input.files = dt.files;
      } catch (_) { /* Safari fallback — value='' is enough */ }
    }
    clearPreview(preview, player);
    hideFeedback(feedback);
  };

  /* ── Video playback modal (vote page) ──────────────────────── */
  window.openVideoModal = function (videoUrl, candidateName) {
    const modal  = document.getElementById('cvVideoModal');
    const player = document.getElementById('cvModalPlayer');
    const title  = document.getElementById('cvVideoModalTitle');
    if (!modal || !player) return;

    if (title) title.innerHTML =
      `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>
       ${candidateName} – Campaign Video`;

    player.src = videoUrl;
    modal.classList.add('show');
    document.body.style.overflow = 'hidden';
  };

  window.closeVideoModal = function () {
    const modal  = document.getElementById('cvVideoModal');
    const player = document.getElementById('cvModalPlayer');
    if (!modal) return;
    if (player) { player.pause(); player.src = ''; }
    modal.classList.remove('show');
    document.body.style.overflow = '';
  };

  /* Close modal on backdrop click */
  document.addEventListener('click', (e) => {
    if (e.target && e.target.id === 'cvVideoModal') {
      window.closeVideoModal();
    }
  });

  /* Close on Escape */
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const modal = document.getElementById('cvVideoModal');
      if (modal && modal.classList.contains('show')) window.closeVideoModal();
    }
  });

  /* ── Helpers ───────────────────────────────────────────────── */
  function showFeedback(el, type, msg) {
    if (!el) return;
    el.textContent = msg;
    el.className = 'cv-video-feedback cv-feedback-' + type;
    el.style.display = 'block';
  }

  function hideFeedback(el) {
    if (!el) return;
    el.style.display = 'none';
    el.textContent = '';
  }

  function clearPreview(preview, player) {
    if (preview) preview.style.display = 'none';
    if (player)  { player.pause(); player.src = ''; }
  }

  function formatDuration(seconds) {
    if (!isFinite(seconds)) return '';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  }

})();
