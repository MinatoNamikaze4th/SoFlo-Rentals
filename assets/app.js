// Shared across all SoFlo Rentals pages.
const API_BASE = "http://127.0.0.1:8000"; // replace with your deployed backend URL

function fmt(n) {
  return '$' + Math.round(n).toLocaleString();
}

async function getJSON(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`${path} failed (${res.status})`);
  return res.json();
}

// ---------- status pill ----------
async function initStatus() {
  const el = document.getElementById('status');
  if (!el) return;
  try {
    const data = await getJSON('/api/health');
    el.textContent = data.claude_configured ? 'connected' : 'connected (chat disabled — no API key set)';
    el.className = 'ok';
  } catch (e) {
    el.textContent = 'backend unreachable — is it running?';
    el.className = 'err';
  }
}

// ---------- nav: active link + shrink-on-scroll ----------
function initNav() {
  const nav = document.querySelector('.nav');
  const here = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav-links a').forEach(a => {
    if (a.getAttribute('href') === here) a.classList.add('active');
  });
  if (!nav) return;
  const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 12);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });
}

// ---------- reveal-on-scroll ----------
function initReveal() {
  const els = document.querySelectorAll('.reveal');
  if (!els.length) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        io.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15 });
  els.forEach(el => io.observe(el));
}

// ---------- back-to-top ----------
function initBackToTop() {
  const btn = document.getElementById('to-top');
  if (!btn) return;
  window.addEventListener('scroll', () => {
    btn.classList.toggle('show', window.scrollY > 500);
  }, { passive: true });
  btn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}

// ---------- count-up ----------
function animateCount(el, target, { decimals = 0, prefix = '', suffix = '', duration = 900 } = {}) {
  const start = performance.now();
  function frame(now) {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    const val = target * eased;
    el.textContent = prefix + val.toFixed(decimals).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + suffix;
    if (t < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

// ---------- bot message formatting ----------
function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// Minimal markdown: **bold**, "- " bullet lines, paragraph breaks. Bot text only.
function formatBotText(text) {
  const lines = escapeHtml(text).split('\n');
  let html = '';
  let inList = false;
  for (const raw of lines) {
    const line = raw.trim();
    if (line.startsWith('- ') || line.startsWith('* ')) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${line.slice(2)}</li>`;
    } else {
      if (inList) { html += '</ul>'; inList = false; }
      if (line) html += `<p>${line}</p>`;
    }
  }
  if (inList) html += '</ul>';
  return html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
}

document.addEventListener('DOMContentLoaded', () => {
  initNav();
  initStatus();
  initReveal();
  initBackToTop();
});
