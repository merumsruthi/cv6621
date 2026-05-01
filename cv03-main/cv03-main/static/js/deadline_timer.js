/**
 * CampusVote – Election Deadline Timer
 * Reads data-deadlines JSON from #deadlineTimerData and shows
 * the nearest upcoming deadline in #deadlineTimerWidget (navbar).
 */
(function () {
  'use strict';

  const dataEl = document.getElementById('deadlineTimerData');
  if (!dataEl) return;

  let deadlines;
  try {
    deadlines = JSON.parse(dataEl.textContent);
  } catch (e) {
    return;
  }

  // Filter to only future deadlines and sort ascending
  const now = () => Date.now();
  const future = deadlines
    .map(d => ({ label: d.label, ts: new Date(d.iso).getTime() }))
    .filter(d => d.ts > now())
    .sort((a, b) => a.ts - b.ts);

  if (!future.length) {
    // No upcoming deadlines — hide widget
    const w = document.getElementById('deadlineTimerWidget');
    if (w) w.style.display = 'none';
    return;
  }

  let currentIdx = 0;   // which deadline we're showing
  let rotateTimer = null;

  const widget     = document.getElementById('deadlineTimerWidget');
  const labelEl    = document.getElementById('dtLabel');
  const countEl    = document.getElementById('dtCount');
  const dotEls     = document.getElementById('dtDots');

  if (!widget || !labelEl || !countEl) return;

  // Build dots if multiple deadlines
  if (future.length > 1 && dotEls) {
    future.forEach((_, i) => {
      const d = document.createElement('span');
      d.className = 'dt-dot' + (i === 0 ? ' dt-dot-active' : '');
      d.addEventListener('click', () => { currentIdx = i; render(); });
      dotEls.appendChild(d);
    });
  }

  function updateDots() {
    if (!dotEls) return;
    dotEls.querySelectorAll('.dt-dot').forEach((d, i) =>
      d.classList.toggle('dt-dot-active', i === currentIdx));
  }

  function pad(n) { return String(n).padStart(2, '0'); }

  function formatCountdown(ms) {
    if (ms <= 0) return 'Ended';
    const totalSec = Math.floor(ms / 1000);
    const days  = Math.floor(totalSec / 86400);
    const hrs   = Math.floor((totalSec % 86400) / 3600);
    const mins  = Math.floor((totalSec % 3600) / 60);
    const secs  = totalSec % 60;
    if (days > 0)  return `${days}d ${pad(hrs)}h ${pad(mins)}m`;
    if (hrs > 0)   return `${pad(hrs)}h ${pad(mins)}m ${pad(secs)}s`;
    return `${pad(mins)}m ${pad(secs)}s`;
  }

  function urgencyClass(ms) {
    const hrs = ms / 3600000;
    if (hrs <= 1)  return 'dt-urgent';
    if (hrs <= 24) return 'dt-warning';
    return 'dt-normal';
  }

  function render() {
    const d   = future[currentIdx];
    const rem = d.ts - now();

    if (rem <= 0) {
      // This deadline passed — move to next
      future.splice(currentIdx, 0);
      if (!future.length) { widget.style.display = 'none'; return; }
      currentIdx = 0;
    }

    labelEl.textContent = d.label;
    countEl.textContent = formatCountdown(rem);

    // Remove old urgency classes
    widget.classList.remove('dt-urgent', 'dt-warning', 'dt-normal');
    widget.classList.add(urgencyClass(rem));

    updateDots();
  }

  // Tick every second
  render();
  setInterval(render, 1000);

  // Rotate through deadlines every 6 seconds if multiple
  if (future.length > 1) {
    rotateTimer = setInterval(() => {
      currentIdx = (currentIdx + 1) % future.length;
      render();
    }, 6000);
  }
})();
