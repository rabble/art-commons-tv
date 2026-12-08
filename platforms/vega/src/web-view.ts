export const galleryUri = "file:///pkg/assets/index.html";
const exitMessage = JSON.stringify({ type: "exit" });

export function allowsNavigation(url: string): boolean {
  return url === galleryUri;
}

export function isExitMessage(event: { url?: string; data: string }, galleryLoaded: boolean): boolean {
  // Vega can emit a message without the URL, so require a trusted completed load.
  return galleryLoaded && (!event.url || allowsNavigation(event.url)) && event.data === exitMessage;
}
