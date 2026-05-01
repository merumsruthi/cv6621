/**
 * CampusVote – Dark Mode Toggle
 * Persists preference in localStorage.
 * Injects the toggle into the navbar on every page.
 * On the landing page it wires up the existing #lpDarkToggle.
 * On all other pages it injects a button into the navbar.
 */
(function () {
  'use strict';

  const STORAGE_KEY = 'cv_dark_mode';
  const html = document.documentElement;

  /* ── Apply saved preference immediately (before paint) ── */
  function applyTheme(dark) {
    if (dark) {
      html.classList.add('dark');
    } else {
      html.classList.remove('dark');
    }
  }

  const saved = localStorage.getItem(STORAGE_KEY);
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  const isDark = saved !== null ? saved === 'true' : prefersDark;
  applyTheme(isDark);

  /* ── Shared toggle logic ── */
  function toggleDark(btn) {
    const nowDark = !html.classList.contains('dark');
    applyTheme(nowDark);
    localStorage.setItem(STORAGE_KEY, nowDark);
    syncAllButtons();

    btn.classList.remove('dm-spin');
    void btn.offsetWidth; // reflow to restart animation
    btn.classList.add('dm-spin');
    btn.addEventListener('animationend', () => btn.classList.remove('dm-spin'), { once: true });
  }

  function syncAllButtons() {
    const dark = html.classList.contains('dark');
    const icon = dark ? '☀️' : '🌙';
    document.querySelectorAll('.cv-dm-toggle').forEach(b => {
      b.textContent = icon;
    });
  }

  /* ── Create a toggle button element ── */
  function makeToggleBtn(id) {
    const btn = document.createElement('button');
    btn.id = id || '';
    btn.className = 'cv-dm-toggle lp-nav-dm-toggle';
    btn.setAttribute('aria-label', 'Toggle dark mode');
    btn.setAttribute('title', 'Toggle dark / light mode');
    btn.textContent = html.classList.contains('dark') ? '☀️' : '🌙';
    btn.addEventListener('click', function () { toggleDark(btn); });
    return btn;
  }

  /* ── Inject into navbar on every page ── */
  function injectNavToggle() {
    // Landing page — wire up existing #lpDarkToggle
    const lpBtn = document.getElementById('lpDarkToggle');
    if (lpBtn) {
      lpBtn.className = 'cv-dm-toggle lp-nav-dm-toggle';
      lpBtn.textContent = html.classList.contains('dark') ? '☀️' : '🌙';
      lpBtn.addEventListener('click', function () { toggleDark(lpBtn); });
      return;
    }

    // Other pages — find the navbar and prepend the toggle before the first link
    // Try all known navbar selectors
    const navSelectors = ['#sdNav .sd-nav-right', '.navbar .navbar-links', '#mainNav .navbar-links'];
    for (const sel of navSelectors) {
      const container = document.querySelector(sel);
      if (container) {
        if (container.querySelector('.cv-dm-toggle')) return; // already injected
        const btn = makeToggleBtn('cvNavDmToggle');
        container.insertBefore(btn, container.firstChild);
        return;
      }
    }

    // Fallback: any nav element
    const nav = document.querySelector('nav');
    if (nav && !nav.querySelector('.cv-dm-toggle')) {
      const btn = makeToggleBtn('cvNavDmToggle');
      nav.appendChild(btn);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', injectNavToggle);
  } else {
    injectNavToggle();
  }
})();
