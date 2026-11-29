/**
 * GET /api/public-config: what the server tells the app before login. No secrets in it:
 *  - demoMode: the server runs DEMO_MODE=true (the app opens the demo account without the login screen)
 *  - mapsBrowserKey: the Google Maps BROWSER key (public by design, referrer-restricted), served at runtime so it
 *    is never baked into the build
 *  - features: which features have their server keys set (true/false only), for "key not set" messages
 * Fetched once per page load. If it fails: no demo, no runtime key, features unknown (empty).
 */
import { getApiBaseUrl } from './apiConfig';

export interface PublicConfig {
  demoMode: boolean;
  registrationEnabled: boolean;
  mapsBrowserKey: string;
  features: Record<string, boolean>;
}

const EMPTY: PublicConfig = { demoMode: false, registrationEnabled: true, mapsBrowserKey: '', features: {} };
let pending: Promise<PublicConfig> | null = null;

export function getPublicConfig(): Promise<PublicConfig> {
  if (!pending) {
    pending = fetch(`${getApiBaseUrl()}/api/public-config`, { credentials: 'include' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data || typeof data !== 'object') return EMPTY;
        return {
          demoMode: data.demoMode === true,
          registrationEnabled: data.registrationEnabled !== false,
          mapsBrowserKey: typeof data.mapsBrowserKey === 'string' ? data.mapsBrowserKey.trim() : '',
          features: data.features && typeof data.features === 'object' ? data.features : {},
        };
      })
      .catch(() => {
        pending = null; // a network blip: ask again next time
        return EMPTY;
      });
  }
  return pending;
}

/** Plain "key not set" lines, one place for every screen. */
export const KEY_NOT_SET = {
  voice: 'OpenAI key not set (OPENAI_API_KEY). Add it to .env and restart to use voice.',
  map: 'Map key not set (GOOGLE_MAPS_BROWSER_KEY). Add it to .env to see the map.',
  ai: 'OpenAI key not set (OPENAI_API_KEY): new trips need it. Add it to .env and restart.',
} as const;
