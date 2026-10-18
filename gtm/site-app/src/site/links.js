// Each page's HTML declares its depth (data-root) and id (data-page), so links and
// public assets resolve relatively and the build deploys under any path.
const body = typeof document !== 'undefined' ? document.body : null;
export const ROOT = body?.dataset.root || './';
export const PAGE = body?.dataset.page || 'home';
export const href = (p = '') => ROOT + p;

export const NAV = [
  { id: 'platform', label: 'Platform', to: 'platform/' },
  { id: 'how', label: 'How it works', to: 'how-it-works/' },
  { id: 'research', label: 'Research', to: 'research/', also: ['teardown', 'teardown-eval'] },
  { id: 'assessment', label: 'Assessment', to: 'assessment/' },
  { id: 'about', label: 'About', to: 'about/' },
];
