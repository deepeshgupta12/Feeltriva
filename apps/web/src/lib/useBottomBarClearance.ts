import { useEffect, useRef } from 'react';

/**
 * For a bar that stays at the bottom of the window while the page scrolls under it.
 *
 * When the keyboard focus moves to a control, the browser scrolls the control into view; without this it can
 * come to rest under the bar, where it cannot be seen (WCAG 2.4.11, Focus Not Obscured). The page is told how
 * much of its lower edge the bar takes, so that a control scrolled into view stops above it. The height is read
 * from the bar itself, since it grows with what is typed in it.
 */
export function useBottomBarClearance<T extends HTMLElement>() {
  const bar = useRef<T>(null);
  useEffect(() => {
    const element = bar.current;
    if (!element) {
      return;
    }
    const page = document.documentElement;
    const apply = () => {
      page.style.scrollPaddingBottom = `${Math.ceil(element.getBoundingClientRect().height) + 8}px`;
    };
    apply();
    const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(apply);
    observer?.observe(element);
    return () => {
      observer?.disconnect();
      page.style.scrollPaddingBottom = '';
    };
  }, []);
  return bar;
}
