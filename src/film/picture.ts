/** A photograph of a page. */
export function picture(className: string, src: string, urgent = false): HTMLImageElement {
  const image = new Image();
  // Some addresses forward media elsewhere. Without this the browser will not print the picture onto the pages.
  image.crossOrigin = 'anonymous';
  image.fetchPriority = urgent ? 'high' : 'low';
  image.className = className;
  image.src = src;
  return image;
}
