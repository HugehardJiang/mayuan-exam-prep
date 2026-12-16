import type { AnswerSource, QuestionTelemetryStat, TelemetryStatsPayload } from '../types';

const CLIENT_ID_KEY = 'mayuan_telemetry_client_v1';
const TELEMETRY_OPT_IN_KEY = 'mayuan_telemetry_enabled_v1';
const ALLOWED_TELEMETRY_SOURCES = new Set<AnswerSource>([
  'practice',
  'exam',
  'multi_drill',
  'judge_drill',
]);

export interface TelemetryQueuedEvent {
  questionId: string;
  selected: string[];
  durationMs: number;
  attemptNumber: number;
  source: AnswerSource;
  optionChangedCount?: number;
  tabHidden?: boolean;
}

function generateClientId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID().replace(/-/g, '').slice(0, 24);
  }
  const rand = Math.random().toString(36).slice(2, 14);
  const ts = Date.now().toString(36);
  return `${ts}${rand}`.slice(0, 24);
}

export function getOrCreateTelemetryClientId(): string {
  try {
    const existing = localStorage.getItem(CLIENT_ID_KEY);
    if (existing && /^[a-zA-Z0-9_-]{8,64}$/.test(existing)) {
      return existing;
    }
    const created = generateClientId();
    localStorage.setItem(CLIENT_ID_KEY, created);
    return created;
  } catch {
    return generateClientId();
  }
}

export function loadTelemetryEnabled(): boolean {
  try {
    const raw = localStorage.getItem(TELEMETRY_OPT_IN_KEY);
    if (raw === '0' || raw === 'false') return false;
    return true;
  } catch {
    return true;
  }
}

export function saveTelemetryEnabled(enabled: boolean): void {
  try {
    localStorage.setItem(TELEMETRY_OPT_IN_KEY, enabled ? '1' : '0');
  } catch {
    // Ignore storage failures in restricted contexts
  }
}

export interface TelemetryStatsFetchResult {
  questions: Record<string, QuestionTelemetryStat>;
  needsSetup: boolean;
  enabled: boolean;
}

export interface TelemetrySetupPayload {
  redisHost: string;
  redisPort: number;
  redisPassword: string;
  redisDb: number;
  mysqlEnabled: boolean;
  mysqlHost: string;
  mysqlPort: number;
  mysqlUser: string;
  mysqlPassword: string;
  mysqlDatabase: string;
  allowedOrigins: string;
  minSamples: number;
  workers: number;
}

export interface TelemetrySetupServiceStatus {
  ok: boolean;
  latencyMs: number;
  message: string;
}

export interface TelemetrySetupTestResponse {
  ok: boolean;
  redis: TelemetrySetupServiceStatus;
  mysql: TelemetrySetupServiceStatus;
}

export interface TelemetrySetupApplyResponse {
  ok: boolean;
  locked?: boolean;
  adminToken?: string;
  workers?: number;
  needsRestartForWorkers?: boolean;
  message?: string;
  redis?: TelemetrySetupServiceStatus;
  mysql?: TelemetrySetupServiceStatus;
}

export async function fetchTelemetryStatsPayload(): Promise<TelemetryStatsFetchResult | null> {
  if (typeof window === 'undefined' || !window.location.protocol.startsWith('http')) {
    return null;
  }
  try {
    const res = await fetch('./api/telemetry/stats', {
      method: 'GET',
      cache: 'default',
    });
    if (!res.ok) return null;
    const payload = (await res.json()) as TelemetryStatsPayload;
    if (payload && payload.questions && typeof payload.questions === 'object') {
      return {
        questions: payload.questions,
        needsSetup: Boolean(payload.needsSetup),
        enabled: payload.enabled !== false,
      };
    }
  } catch {
    // Silent fallback when offline or telemetry backend disabled
  }
  return null;
}

export async function fetchTelemetryStats(): Promise<Record<string, QuestionTelemetryStat> | null> {
  const res = await fetchTelemetryStatsPayload();
  return res ? res.questions : null;
}

export async function testTelemetrySetup(
  config: TelemetrySetupPayload,
): Promise<TelemetrySetupTestResponse> {
  const res = await fetch('./api/telemetry/setup/test', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  return (await res.json()) as TelemetrySetupTestResponse;
}

export async function applyTelemetrySetup(
  config: TelemetrySetupPayload,
): Promise<TelemetrySetupApplyResponse> {
  const res = await fetch('./api/telemetry/setup/apply', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  return (await res.json()) as TelemetrySetupApplyResponse;
}

export class TelemetryCollector {
  private queue: TelemetryQueuedEvent[] = [];
  private flushTimer: number | null = null;
  private disabledUntil = 0;
  private enabled = true;
  private listenersBound = false;

  constructor(initialEnabled = true) {
    this.enabled = initialEnabled;
  }

  public setEnabled(next: boolean): void {
    this.enabled = next;
    if (!next) {
      this.queue = [];
      this.clearTimer();
    }
  }

  public isEnabled(): boolean {
    return this.enabled;
  }

  public bindLifecycle(): () => void {
    if (typeof window === 'undefined' || this.listenersBound) {
      return () => {};
    }
    this.listenersBound = true;
    const onHide = () => {
      if (document.visibilityState === 'hidden') {
        this.flush(true);
      }
    };
    const onPageHide = () => {
      this.flush(true);
    };
    document.addEventListener('visibilitychange', onHide);
    window.addEventListener('pagehide', onPageHide);
    return () => {
      document.removeEventListener('visibilitychange', onHide);
      window.removeEventListener('pagehide', onPageHide);
      this.listenersBound = false;
    };
  }

  public record(ev: TelemetryQueuedEvent): void {
    if (!this.enabled) return;
    if (typeof window === 'undefined' || !window.location.protocol.startsWith('http')) return;
    if (Date.now() < this.disabledUntil) return;
    if (!ALLOWED_TELEMETRY_SOURCES.has(ev.source) || ev.attemptNumber !== 1) return;
    if (!ev.selected.length) return;

    this.queue.push({
      questionId: ev.questionId,
      selected: [...ev.selected],
      durationMs: Math.max(0, Math.round(ev.durationMs)),
      attemptNumber: 1,
      source: ev.source,
      optionChangedCount: ev.optionChangedCount,
      tabHidden: ev.tabHidden,
    });

    if (this.queue.length >= 6) {
      this.flush(false);
    } else if (this.flushTimer === null) {
      this.flushTimer = window.setTimeout(() => {
        this.flushTimer = null;
        this.flush(false);
      }, 15_000);
    }
  }

  public flush(useBeacon = false): void {
    this.clearTimer();
    if (!this.enabled || this.queue.length === 0) return;
    if (typeof window === 'undefined' || !window.location.protocol.startsWith('http')) {
      this.queue = [];
      return;
    }
    if (Date.now() < this.disabledUntil) {
      this.queue = [];
      return;
    }

    const events = this.queue.splice(0, 20);
    const body = JSON.stringify({
      clientId: getOrCreateTelemetryClientId(),
      events,
    });

    if (
      useBeacon &&
      typeof navigator !== 'undefined' &&
      typeof navigator.sendBeacon === 'function'
    ) {
      try {
        const blob = new Blob([body], { type: 'application/json' });
        if (navigator.sendBeacon('./api/telemetry/events', blob)) {
          if (this.queue.length > 0) this.flush(true);
          return;
        }
      } catch {
        // Fallback to keepalive fetch below
      }
    }

    fetch('./api/telemetry/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      keepalive: true,
    })
      .then((res) => {
        if (res.status === 404 || res.status === 503) {
          // Backend telemetry disabled; quiet backoff for 10 minutes
          this.disabledUntil = Date.now() + 10 * 60_000;
        }
      })
      .catch(() => {
        // Ignore network drops cleanly without blocking learning UX
      });
  }

  private clearTimer(): void {
    if (this.flushTimer !== null && typeof window !== 'undefined') {
      window.clearTimeout(this.flushTimer);
      this.flushTimer = null;
    }
  }
}

export const telemetryCollector = new TelemetryCollector(loadTelemetryEnabled());
