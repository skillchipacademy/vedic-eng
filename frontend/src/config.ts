const sourceRevision = import.meta.env.VITE_SOURCE_REVISION || 'v0.1.0'

export const appConfig = {
  name: import.meta.env.VITE_APP_NAME || 'Vedic Astro',
  tagline: import.meta.env.VITE_APP_TAGLINE || 'Ancient Wisdom. Modern Intelligence.',
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, ''),
  supportEmail: import.meta.env.VITE_SUPPORT_EMAIL || 'anandh.zephyr@gmail.com',
  sourceUrl: `https://github.com/skillchipacademy/vedic-eng/tree/${sourceRevision}`,
} as const
