// app.js — shared utilities across all CodeSync pages

/**
 * Show a small toast notification at the bottom right.
 * type: 'ok' | 'err' | 'info'
 */
function toast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);

  // Remove after animation completes (3s total)
  setTimeout(() => el.remove(), 3100);
}

/** Safely escape HTML to avoid XSS */
function esc(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Format a unix timestamp as HH:MM */
function fmtTime(ts) {
  return new Date(ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/** Pick a file dot color based on extension */
function fileColor(name) {
  if (name.endsWith('.py'))   return '#C3E88D';
  if (name.endsWith('.js'))   return '#FFB547';
  if (name.endsWith('.ts'))   return '#38BDF8';
  if (name.endsWith('.html')) return '#FF5C8A';
  if (name.endsWith('.css'))  return '#7C6FFF';
  if (name.endsWith('.json')) return '#FFCB6B';
  if (name.endsWith('.md'))   return '#89DDFF';
  if (name.endsWith('.sh'))   return '#C3E88D';
  return '#7A8099';
}

/** Guess a default language from filename */
function langFromFile(filename) {
  if (filename.endsWith('.py'))    return 'python';
  if (filename.endsWith('.js'))    return 'javascript';
  if (filename.endsWith('.sh'))    return 'bash';
  return 'python';
}