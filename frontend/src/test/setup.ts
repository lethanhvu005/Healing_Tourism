import "@testing-library/jest-dom/vitest";

// jsdom does not implement browser media/visibility/layout observers.
Object.defineProperty(window, "matchMedia", { writable: true, value: ((query: string) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} })) });
class TestObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.IntersectionObserver = TestObserver as unknown as typeof IntersectionObserver;
globalThis.ResizeObserver = TestObserver as unknown as typeof ResizeObserver;
