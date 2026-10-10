// Relay only the observed account-bootstrap rate limit. No network interception or payloads.
(() => {
  addEventListener("unhandledrejection", event => {
    const message = String(event.reason);
    if (/ApiError: https:\/\/(?:x\.com|twitter\.com)\/i\/api\/graphql\/[^/\s]+\/Viewer HTTP-429(?:\s|$)/.test(message)) {
      document.documentElement.setAttribute("data-ti-x-rate-limited", "true");
    }
  });
})();
