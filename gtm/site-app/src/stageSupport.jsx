import { Component, useEffect, useState } from 'react';

// DOM-side helpers shared by the Home stage and the sub-page accents. Nothing here
// imports three, so pages can decide whether to fetch the 3D bundle at all.

export function hasWebGL2() {
  try {
    return !!(navigator.gpu || document.createElement('canvas').getContext('webgl2'));
  } catch {
    return false;
  }
}

// A failed 3D mount (no adapter, shader compile error) falls back to the static page.
export class StageBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(err) {
    console.warn('[stage] 3D disabled, showing static page:', err?.message ?? err);
    this.props.onFail();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

// false while the tab is hidden, so canvases can stop their frame loop.
export function usePageVisible() {
  const [visible, setVisible] = useState(() => document.visibilityState !== 'hidden');
  useEffect(() => {
    const on = () => setVisible(document.visibilityState !== 'hidden');
    document.addEventListener('visibilitychange', on);
    return () => document.removeEventListener('visibilitychange', on);
  }, []);
  return visible;
}

// Runs `start` once the main thread is idle (after first paint), so 3D never
// competes with the LCP text.
export function whenIdle(start, timeout = 1200) {
  if ('requestIdleCallback' in window) {
    const id = requestIdleCallback(start, { timeout });
    return () => cancelIdleCallback(id);
  }
  const id = setTimeout(start, 400);
  return () => clearTimeout(id);
}
