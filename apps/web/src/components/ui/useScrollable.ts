import { useCallback, useRef, useState } from 'react';

/**
 * Says whether a box has more content than fits, so that it can be made reachable with the keyboard only then:
 * a box that scrolls must be able to take the focus (it is scrolled with the arrow keys), and one that does not
 * scroll should not be one more stop on the way through a dialog.
 */
export function useScrollable<T extends HTMLElement>(): readonly [(node: T | null) => void, boolean] {
  const [scrollable, setScrollable] = useState(false);
  const observer = useRef<ResizeObserver | null>(null);
  const ref = useCallback((node: T | null) => {
    observer.current?.disconnect();
    observer.current = null;
    if (!node) {
      return;
    }
    const measure = () => setScrollable(node.scrollHeight > node.clientHeight + 1);
    measure();
    if (typeof ResizeObserver === 'undefined') {
      return;
    }
    // The box itself changes with the window; what is in it changes with its content.
    observer.current = new ResizeObserver(measure);
    observer.current.observe(node);
    for (const child of node.children) {
      observer.current.observe(child);
    }
  }, []);
  return [ref, scrollable] as const;
}
