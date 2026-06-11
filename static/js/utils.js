/**
 * Shared utility functions
 */

/** Debounce a function call */
export function debounce(fn, delay = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

/** Format date to Korean locale string */
export function formatDate(dateStr) {
  const d = new Date(dateStr);
  return d.toLocaleDateString('ko-KR', { year: 'numeric', month: '2-digit', day: '2-digit' });
}

/** Truncate text with ellipsis */
export function truncate(text, maxLength = 80) {
  if (!text || text.length <= maxLength) return text;
  return text.slice(0, maxLength).trimEnd() + '…';
}

/** Category label & color map */
export const CATEGORY_MAP = {
  work:    { label: '일자리',   color: '#e57373', bg: '#fdecea' },
  housing: { label: '주거',     color: '#1565c0', bg: '#e3f2fd' },
  edu:     { label: '교육',     color: '#2e7d32', bg: '#e8f5e9' },
  culture: { label: '문화',     color: '#e65100', bg: '#fff3e0' },
  welfare: { label: '생활복지', color: '#6a1b9a', bg: '#f3e5f5' },
  finance: { label: '금융',     color: '#00695c', bg: '#e0f2f1' },
};

/** Get category badge HTML */
export function categoryBadge(catId) {
  const cat = CATEGORY_MAP[catId];
  if (!cat) return '';
  return `<span class="badge" style="background:${cat.bg};color:${cat.color}">${cat.label}</span>`;
}

/** Show a simple toast notification */
export function showToast(message, type = 'success', duration = 3000) {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.style.cssText = `
      position:fixed; bottom:24px; right:24px;
      display:flex; flex-direction:column; gap:10px;
      z-index:var(--z-toast, 400);
    `;
    document.body.append(container);
  }

  const toast = document.createElement('div');
  const colors = { success: '#2d9e5f', error: '#e63946', info: '#4895ef', warning: '#f4a261' };
  toast.style.cssText = `
    padding: 12px 20px;
    background: ${colors[type] || colors.success};
    color: white;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    box-shadow: 0 4px 16px rgba(0,0,0,0.15);
    opacity: 0;
    transform: translateY(10px);
    transition: all 0.25s ease;
    cursor: pointer;
    max-width: 320px;
  `;
  toast.textContent = message;
  container.append(toast);

  requestAnimationFrame(() => {
    toast.style.opacity = '1';
    toast.style.transform = 'translateY(0)';
  });

  const dismiss = () => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    setTimeout(() => toast.remove(), 300);
  };
  toast.addEventListener('click', dismiss);
  setTimeout(dismiss, duration);
}

/** Simple form validation helper */
export function validateEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

export function validatePassword(pw) {
  return pw.length >= 8;
}

/** Get / set simple in-memory state via sessionStorage wrapper */
export function getState(key) {
  try { return JSON.parse(sessionStorage.getItem(`policity_${key}`)); }
  catch { return null; }
}

export function setState(key, value) {
  try { sessionStorage.setItem(`policity_${key}`, JSON.stringify(value)); }
  catch { /* quota exceeded */ }
}
