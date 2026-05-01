/* ═══════════════════════════════════════════════════════════════
   CampusVote – JavaScript
   ═══════════════════════════════════════════════════════════════ */

document.addEventListener('DOMContentLoaded', () => {
  initNavbar();
  initScrollReveal();
  initStagger();
  initCountUp();
  initProgressBars();
  initRipple();
  initFlashDismiss();
  initBarChart();
  initCountdown();
  initQuotes();
  initErrorShake();
  initHeroAnimations();
});

/* ─── Hero Load Animations ─────────────────────────────────────── */
function initHeroAnimations() {
  const heroLeft = document.querySelector('.anim-slide-left');
  const heroRight = document.querySelector('.anim-slide-right-img');
  
  if (heroLeft) {
    heroLeft.style.opacity = '0';
    setTimeout(() => {
      heroLeft.style.transition = 'opacity 0.8s ease, transform 0.8s ease';
      heroLeft.style.opacity = '1';
      heroLeft.style.transform = 'translateX(0)';
    }, 100);
  }
  
  if (heroRight) {
    heroRight.style.opacity = '0';
    setTimeout(() => {
      heroRight.style.transition = 'opacity 0.8s ease, transform 0.8s ease';
      heroRight.style.opacity = '1';
      heroRight.style.transform = 'translateX(0)';
    }, 300);
  }
}

/* ─── Navbar scroll shadow ─────────────────────────────────────── */
function initNavbar() {
  const nav = document.querySelector('.navbar');
  if (!nav) return;
  window.addEventListener('scroll', () => {
    nav.classList.toggle('scrolled', window.scrollY > 30);
  });
}

/* ─── IntersectionObserver Scroll Reveal ────────────────────────── */
function initScrollReveal() {
  const els = document.querySelectorAll('.reveal, .anim-zoom, .anim-fade-up, .anim-slide-right, .anim-slide-down');
  if (!els.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => { 
      if (e.isIntersecting) { 
        e.target.classList.add('visible'); 
        if(e.target.className.includes('anim-')) {
          e.target.style.animationPlayState = 'running';
        }
        observer.unobserve(e.target); 
      } 
    });
  }, { threshold: 0.15 });
  els.forEach(el => {
    if(el.className.includes('anim-')) {
      el.style.animationPlayState = 'paused';
    }
    observer.observe(el);
  });
}

/* ─── Stagger animation on load ────────────────────────────────── */
function initStagger() {
  const groups = document.querySelectorAll('.stagger');
  if (!groups.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('animate'); observer.unobserve(e.target); } });
  }, { threshold: 0.1 });
  groups.forEach(g => observer.observe(g));
}

/* ─── Count-Up Animation ──────────────────────────────────────── */
function initCountUp() {
  const nums = document.querySelectorAll('.count-up');
  if (!nums.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const target = parseInt(el.dataset.target, 10) || 0;
        animateCount(el, 0, target, 1200);
        observer.unobserve(el);
      }
    });
  }, { threshold: 0.3 });
  nums.forEach(n => observer.observe(n));
}

function animateCount(el, start, end, duration) {
  const range = end - start;
  if (range === 0) { el.textContent = end; return; }
  let startTime = null;
  function step(ts) {
    if (!startTime) startTime = ts;
    const progress = Math.min((ts - startTime) / duration, 1);
    el.textContent = Math.floor(progress * range + start);
    if (progress < 1) requestAnimationFrame(step);
    else el.textContent = end;
  }
  requestAnimationFrame(step);
}

/* ─── Progress Bars ────────────────────────────────────────────── */
function initProgressBars() {
  const bars = document.querySelectorAll('.progress-fill');
  if (!bars.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.width = e.target.dataset.width || '0%';
        observer.unobserve(e.target);
      }
    });
  }, { threshold: 0.3 });
  bars.forEach(b => observer.observe(b));
}

/* ─── Ripple Effect ────────────────────────────────────────────── */
function initRipple() {
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn');
    if (!btn) return;
    const ripple = document.createElement('span');
    ripple.classList.add('ripple');
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    ripple.style.width = ripple.style.height = size + 'px';
    ripple.style.left = (e.clientX - rect.left - size / 2) + 'px';
    ripple.style.top = (e.clientY - rect.top - size / 2) + 'px';
    btn.appendChild(ripple);
    ripple.addEventListener('animationend', () => ripple.remove());
  });
}

/* ─── Flash message auto-dismiss ───────────────────────────────── */
function initFlashDismiss() {
  const msgs = document.querySelectorAll('.flash-msg');
  msgs.forEach((m, i) => {
    setTimeout(() => {
      m.style.transition = 'opacity 0.4s, transform 0.4s';
      m.style.opacity = '0';
      m.style.transform = 'translateX(100%)';
      setTimeout(() => m.remove(), 400);
    }, 3000 + i * 500);
  });
}

/* ─── Login Tab Toggle ─────────────────────────────────────────── */
function switchTab(tab) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
  const loginType = document.getElementById('loginType');
  const rollLabel = document.getElementById('rollLabel');
  const regFields = document.getElementById('registerFields');
  const submitBtns = document.getElementById('submitBtns');

  if (loginType) loginType.value = tab;
  
  if (tab === 'admin') {
    if (rollLabel) rollLabel.textContent = 'Username';
    if (regFields) regFields.style.display = 'none';
    if (submitBtns) submitBtns.querySelector('.btn-outline')?.style.setProperty('display', 'none');
  } else if (tab === 'class_teacher') {
    if (rollLabel) rollLabel.textContent = 'Teacher ID';
    if (regFields) regFields.style.display = 'none';
    if (submitBtns) submitBtns.querySelector('.btn-outline')?.style.setProperty('display', 'none');
  } else {
    if (rollLabel) rollLabel.textContent = 'Roll Number';
    if (regFields) regFields.style.display = 'block';
    if (submitBtns) submitBtns.querySelector('.btn-outline')?.style.setProperty('display', 'inline-flex');
  }
}

/* ─── Countdown Timer ──────────────────────────────────────────── */
function initCountdown() {
  const timers = document.querySelectorAll('.countdown-timer');
  if (!timers.length) return;
  
  setInterval(() => {
    timers.forEach(timer => {
      const targetStr = timer.dataset.target;
      if (!targetStr) return;
      const targetDate = new Date(targetStr).getTime();
      const now = new Date().getTime();
      const distance = targetDate - now;

      if (distance < 0) {
        timer.innerHTML = "00h 00m 00s";
        return;
      }

      const days = Math.floor(distance / (1000 * 60 * 60 * 24));
      const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
      const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
      const seconds = Math.floor((distance % (1000 * 60)) / 1000);

      let text = "";
      if (days > 0) text += days + "d ";
      text += (hours < 10 ? "0" : "") + hours + "h ";
      text += (minutes < 10 ? "0" : "") + minutes + "m ";
      text += (seconds < 10 ? "0" : "") + seconds + "s";
      timer.innerHTML = text;
    });
  }, 1000);
}

/* ─── Vote Casting via AJAX ────────────────────────────────────── */
function castVote(candidateId, electionId) {
  // Fallback
  castVoteWithPosition(candidateId, electionId, 'general');
}

function castVoteWithPosition(candidateId, electionId, position) {
  if (!confirm('Are you sure you want to vote for this candidate? This cannot be undone.')) return;

  const formData = new FormData();
  formData.append('candidate_id', candidateId);
  formData.append('election_id', electionId);
  formData.append('position', position);

  fetch('/cast-vote', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      if (data.success) {
        showVoteConfirmation();
        // Disable all vote buttons in the same position group
        document.querySelectorAll('.btn-vote').forEach(b => {
          // Simplistic approach: disable all or we could disable just for that position
          b.disabled = true;
          b.textContent = 'Voted';
          b.classList.remove('btn-vote', 'btn-glow');
          b.classList.add('btn-success');
          b.style.animation = 'none';
        });
        setTimeout(() => location.reload(), 2000);
      } else {
        alert(data.message || 'Vote failed.');
      }
    })
    .catch(() => alert('An error occurred. Please try again.'));
}

/* ─── Profile & Certificate Gallery ────────────────────────────── */
function openCandidateProfile(candidate) {
  document.getElementById('galleryCandidateName').textContent = candidate.name + ' - Profile';
  document.getElementById('galleryManifesto').textContent = candidate.manifesto || 'No manifesto provided.';
  document.getElementById('galleryAchievements').textContent = candidate.achievements || 'No achievements listed.';
  
  const container = document.getElementById('galleryContainer');
  const noMsg = document.getElementById('noCertificatesMsg');
  container.innerHTML = '';
  
  if (!candidate.certificates || candidate.certificates.length === 0) {
    noMsg.style.display = 'block';
  } else {
    noMsg.style.display = 'none';
    candidate.certificates.forEach((cert, idx) => {
      const isImg = cert.file_path.match(/\.(jpeg|jpg|gif|png)$/i);
      const url = '/static/uploads/certificates/' + cert.file_path;
      
      const card = document.createElement('div');
      card.className = 'glass-card anim-zoom';
      card.style.animationDelay = (idx * 0.1) + 's';
      card.style.padding = '10px';
      card.style.textAlign = 'center';
      
      const preview = document.createElement('div');
      preview.style.height = '100px';
      preview.style.background = 'rgba(255,255,255,0.05)';
      preview.style.borderRadius = '8px';
      preview.style.marginBottom = '10px';
      preview.style.display = 'flex';
      preview.style.alignItems = 'center';
      preview.style.justifyContent = 'center';
      preview.style.overflow = 'hidden';
      
      if (isImg) {
        preview.innerHTML = `<img src="${url}" style="width:100%; height:100%; object-fit:cover;">`;
      } else {
        preview.innerHTML = `<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>`;
      }
      
      card.innerHTML = `
        ${preview.outerHTML}
        <div style="font-size:0.75rem; color:var(--text-muted); margin-bottom:10px; text-overflow:ellipsis; overflow:hidden; white-space:nowrap;">Cert ${idx+1}</div>
        <a href="${url}" target="_blank" class="btn btn-outline btn-sm" style="font-size:0.75rem; padding:4px 8px; width:100%;">View File</a>
      `;
      container.appendChild(card);
    });
  }
  
  const modal = document.getElementById('certificateGalleryModal');
  modal.classList.add('show');
  modal.querySelector('.modal-content').classList.add('anim-zoom');
}

/* ─── Compare Candidates Logic ─────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  const checkboxes = document.querySelectorAll('.compare-checkbox');
  const floatingBtn = document.getElementById('compareFloatingBtn');
  const countSpan = document.getElementById('compareCount');
  
  if(!checkboxes.length) return;

  checkboxes.forEach(cb => {
    cb.addEventListener('change', () => {
      const selected = Array.from(checkboxes).filter(c => c.checked);
      if (selected.length > 0) {
        const targetPos = selected[0].dataset.pos;
        if (cb.dataset.pos !== targetPos) {
          alert('You can only compare candidates running for the same position.');
          cb.checked = false;
          return;
        }
      }
      
      const newSelected = Array.from(checkboxes).filter(c => c.checked);
      countSpan.textContent = newSelected.length;
      
      if (newSelected.length >= 2) {
        floatingBtn.style.display = 'block';
      } else {
        floatingBtn.style.display = 'none';
      }
    });
  });
});

function openComparisonModal() {
  const selected = Array.from(document.querySelectorAll('.compare-checkbox:checked'));
  const grid = document.getElementById('comparisonGrid');
  grid.innerHTML = '';
  
  selected.forEach(cb => {
    const certs = JSON.parse(cb.dataset.certs || '[]');
    const card = document.createElement('div');
    card.className = 'glass-card anim-zoom';
    card.style.padding = '20px';
    
    card.innerHTML = `
      <div style="text-align:center; margin-bottom:15px;">
        <img src="${cb.dataset.photo}" style="width:80px; height:80px; border-radius:50%; object-fit:cover; margin-bottom:10px;">
        <h3>${cb.dataset.name}</h3>
      </div>
      <div style="margin-bottom:15px;">
        <h5 style="color:var(--primary); margin-bottom:5px;">Manifesto</h5>
        <p style="font-size:0.85rem; color:var(--text-muted);">${cb.dataset.manifesto || 'None'}</p>
      </div>
      <div style="margin-bottom:15px;">
        <h5 style="color:var(--primary); margin-bottom:5px;">Achievements</h5>
        <p style="font-size:0.85rem; color:var(--text-muted);">${cb.dataset.achievements || 'None'}</p>
      </div>
      <div>
        <h5 style="color:var(--primary); margin-bottom:5px;">Certificates (${certs.length})</h5>
        <div style="display:flex; gap:10px; overflow-x:auto; padding-bottom:5px;">
          ${certs.map(c => `
            <a href="/static/uploads/certificates/${c.file_path}" target="_blank" style="flex-shrink:0; width:50px; height:50px; background:rgba(255,255,255,0.05); border-radius:4px; display:flex; align-items:center; justify-content:center;">
              📄
            </a>
          `).join('')}
        </div>
      </div>
    `;
    grid.appendChild(card);
  });
  
  document.getElementById('comparisonModal').classList.add('show');
}

function showVoteConfirmation() {
  const overlay = document.getElementById('voteConfirmation');
  if (overlay) {
    overlay.classList.add('show');
    setTimeout(() => { overlay.classList.remove('show'); }, 3000);
  }
}

/* ─── Bar Chart Animation ──────────────────────────────────────── */
function initBarChart() {
  const bars = document.querySelectorAll('.chart-bar');
  if (!bars.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.height = e.target.dataset.height || '0px';
        observer.unobserve(e.target);
      }
    });
  }, { threshold: 0.1 });
  bars.forEach(b => observer.observe(b));
}

/* ─── Modal ────────────────────────────────────────────────────── */
function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add('show');
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove('show');
}

/* Close modal on overlay click */
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('show');
  }
});

/* ─── Register form toggle ─────────────────────────────────────── */
function showRegisterForm() {
  const loginForm = document.getElementById('loginFormFields');
  const registerForm = document.getElementById('registerFormFields');
  if (loginForm && registerForm) {
    loginForm.style.display = loginForm.style.display === 'none' ? 'block' : 'none';
    registerForm.style.display = registerForm.style.display === 'none' ? 'block' : 'none';
  }
}

/* ─── Quotes Crossfade ─────────────────────────────────────────── */
function initQuotes() {
  const slides = document.querySelectorAll('.quote-slide');
  if (!slides.length) return;
  let current = 0;
  slides[current].classList.add('active');
  setInterval(() => {
    slides[current].classList.remove('active');
    current = (current + 1) % slides.length;
    slides[current].classList.add('active');
  }, 6000);
}

/* ─── Confetti ─────────────────────────────────────────────────── */
function triggerConfetti() {
  const container = document.body;
  const colors = ['#ff6b35', '#ffb347', '#2cb67d', '#f9a826', '#e53170', '#ffd700'];
  for (let i = 0; i < 50; i++) {
    const conf = document.createElement('div');
    conf.classList.add('confetti');
    conf.style.left = Math.random() * 100 + 'vw';
    conf.style.background = colors[Math.floor(Math.random() * colors.length)];
    conf.style.animationDuration = (Math.random() * 3 + 2) + 's';
    conf.style.animationDelay = Math.random() * 2 + 's';
    container.appendChild(conf);
    setTimeout(() => conf.remove(), 6000);
  }
}

/* ─── Error Shake ──────────────────────────────────────────────── */
function initErrorShake() {
  const flashDanger = document.querySelector('.flash-msg.danger');
  if (flashDanger) {
    const loginCard = document.querySelector('.login-card');
    if (loginCard) loginCard.classList.add('shake-error');
  }
}


/* ═══════════════════════════════════════════════════════════════
   GREEN THEME – Landing Page & Dashboard JS
   ═══════════════════════════════════════════════════════════════ */

document.addEventListener('DOMContentLoaded', () => {
  initLpNavbar();
  initLpReveal();
  initLpSlider();
  initLpHamburger();
  initSdProgressBars();
});

/* ─── Landing Navbar scroll effect ────────────────────────────── */
function initLpNavbar() {
  const nav = document.getElementById('lpNav') || document.getElementById('sdNav');
  if (!nav) return;
  window.addEventListener('scroll', () => {
    nav.classList.toggle('lp-nav-scrolled', window.scrollY > 40);
  }, { passive: true });
}

/* ─── Scroll Reveal for .lp-reveal elements ───────────────────── */
function initLpReveal() {
  const els = document.querySelectorAll('.lp-reveal');
  if (!els.length) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        // Respect animation-delay set inline
        const delay = parseFloat(e.target.style.animationDelay) || 0;
        setTimeout(() => e.target.classList.add('lp-visible'), delay * 1000);
        io.unobserve(e.target);
      }
    });
  }, { threshold: 0.12 });
  els.forEach(el => io.observe(el));
}

/* ─── Hamburger menu toggle ────────────────────────────────────── */
function initLpHamburger() {
  const btn   = document.getElementById('lpHamburger');
  const links = document.getElementById('lpNavLinks');
  if (!btn || !links) return;
  btn.addEventListener('click', () => {
    links.classList.toggle('lp-nav-open');
    btn.setAttribute('aria-expanded', links.classList.contains('lp-nav-open'));
  });
  // Close on link click
  links.querySelectorAll('a').forEach(a => {
    a.addEventListener('click', () => links.classList.remove('lp-nav-open'));
  });
}

/* ─── Announcements Slider ─────────────────────────────────────── */
function initLpSlider() {
  const slider   = document.getElementById('lpSlider');
  const dotsWrap = document.getElementById('lpSliderDots');
  const prevBtn  = document.getElementById('lpSliderPrev');
  const nextBtn  = document.getElementById('lpSliderNext');
  if (!slider) return;

  const slides = Array.from(slider.querySelectorAll('.lp-slide'));
  let current  = 0;
  let autoTimer = null;

  // Build dots
  slides.forEach((_, i) => {
    const dot = document.createElement('button');
    dot.className = 'lp-slider-dot' + (i === 0 ? ' lp-dot-active' : '');
    dot.setAttribute('aria-label', `Slide ${i + 1}`);
    dot.addEventListener('click', () => goTo(i));
    dotsWrap.appendChild(dot);
  });

  function goTo(idx) {
    slides[current].classList.remove('lp-slide-active');
    dotsWrap.children[current].classList.remove('lp-dot-active');
    current = (idx + slides.length) % slides.length;
    slides[current].classList.add('lp-slide-active');
    dotsWrap.children[current].classList.add('lp-dot-active');
  }

  function startAuto() {
    autoTimer = setInterval(() => goTo(current + 1), 5000);
  }
  function stopAuto() { clearInterval(autoTimer); }

  prevBtn && prevBtn.addEventListener('click', () => { stopAuto(); goTo(current - 1); startAuto(); });
  nextBtn && nextBtn.addEventListener('click', () => { stopAuto(); goTo(current + 1); startAuto(); });

  // Swipe support
  let touchStartX = 0;
  slider.addEventListener('touchstart', e => { touchStartX = e.touches[0].clientX; }, { passive: true });
  slider.addEventListener('touchend', e => {
    const diff = touchStartX - e.changedTouches[0].clientX;
    if (Math.abs(diff) > 40) { stopAuto(); goTo(diff > 0 ? current + 1 : current - 1); startAuto(); }
  });

  startAuto();
}

/* ─── Dashboard progress bars (green theme) ───────────────────── */
function initSdProgressBars() {
  const bars = document.querySelectorAll('.sd-progress-fill');
  if (!bars.length) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.width = e.target.dataset.width || '0%';
        io.unobserve(e.target);
      }
    });
  }, { threshold: 0.3 });
  bars.forEach(b => io.observe(b));
}


/* ═══════════════════════════════════════════════════════════════
   ABOUT US MODAL
   ═══════════════════════════════════════════════════════════════ */

function openAboutModal() {
  const overlay = document.getElementById('aboutModal');
  if (!overlay) return;

  overlay.classList.add('about-open');
  document.body.style.overflow = 'hidden';

  // Reset scroll position each time it opens
  const body = overlay.querySelector('.about-body');
  if (body) body.scrollTop = 0;

  // Close mobile nav if open
  const navLinks = document.getElementById('lpNavLinks');
  if (navLinks) navLinks.classList.remove('lp-nav-open');

  // Trap focus inside modal
  overlay.focus && overlay.focus();
}

function closeAboutModal() {
  const overlay = document.getElementById('aboutModal');
  if (!overlay) return;

  // Animate out
  const modal = overlay.querySelector('.about-modal');
  if (modal) {
    modal.style.animation = 'aboutModalOut 0.25s cubic-bezier(0.4, 0, 1, 1) forwards';
    setTimeout(() => {
      overlay.classList.remove('about-open');
      modal.style.animation = '';
      document.body.style.overflow = '';
    }, 240);
  } else {
    overlay.classList.remove('about-open');
    document.body.style.overflow = '';
  }
}

function handleAboutOverlayClick(e) {
  // Close only when clicking the backdrop, not the modal itself
  if (e.target === document.getElementById('aboutModal')) {
    closeAboutModal();
  }
}

// Close on Escape key
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    const overlay = document.getElementById('aboutModal');
    if (overlay && overlay.classList.contains('about-open')) {
      closeAboutModal();
    }
  }
});

// Add close-out keyframe once DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  if (!document.getElementById('aboutModalKeyframes')) {
    const style = document.createElement('style');
    style.id = 'aboutModalKeyframes';
    style.textContent = `
      @keyframes aboutModalOut {
        from { opacity: 1; transform: scale(1) translateY(0); }
        to   { opacity: 0; transform: scale(0.90) translateY(16px); }
      }
    `;
    document.head.appendChild(style);
  }
});
