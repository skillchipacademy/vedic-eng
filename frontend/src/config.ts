// Placeholder until the operator provides a real support address (Phase 7
// Step 2); shown as-is on the Privacy Notice and Beta Terms pages rather
// than a fabricated address.
const DEFAULT_SUPPORT_EMAIL = '[operator contact email — to be provided]'

export const appConfig = {
  name: import.meta.env.VITE_APP_NAME || 'Vedic Astro',
  tagline: import.meta.env.VITE_APP_TAGLINE || 'Ancient Wisdom. Modern Intelligence.',
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, ''),
  supportEmail: import.meta.env.VITE_SUPPORT_EMAIL || DEFAULT_SUPPORT_EMAIL,
} as const
