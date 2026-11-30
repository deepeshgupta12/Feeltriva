/** Loads a page afresh: everything the current page held in memory is gone, as after closing the tab. */
export function loadPage(path: string): void {
  window.location.assign(path);
}
