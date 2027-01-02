import * as Sentry from '@sentry/node';

// Synthetic SDK lab only. The transport records envelopes in memory.
const marker = 'SYNTHETIC_SECRET_A';
const keepMarker = process.argv.slice(2).join(' ') === '--keep-marker';
if (process.argv.length > 2 && !keepMarker) {
  throw new Error('Only --keep-marker is supported');
}
const envelopes = [];
Sentry.init({
  dsn: 'https://synthetic@127.0.0.1/1',
  defaultIntegrations: false,
  skipOpenTelemetrySetup: true,
  sendClientReports: false,
  sampleRate: 1,
  tracesSampleRate: 0,
  transport: () => ({
    send(envelope) {
      envelopes.push(structuredClone(envelope));
      return Promise.resolve({ statusCode: 200 });
    },
    flush: () => Promise.resolve(true),
  }),
  beforeSend(event) {
    if (keepMarker) return event;
    // Demonstrates the hook on a known synthetic marker, not a general scrubber.
    return JSON.parse(JSON.stringify(event).replaceAll(marker, '[REDACTED]'));
  },
});

const eventIds = [];
try {
  for (const label of ['alpha', 'beta']) {
    Sentry.withScope(scope => {
      scope.setTag('lab_case', label);
      scope.setExtra('synthetic_field', marker);
      eventIds.push(Sentry.captureException(new Error(`lab-${label}-${marker}`)));
    });
  }
  const flushed = await Sentry.flush(2000);
  const events = envelopes.flatMap(([, items]) => items)
    .filter(([header]) => header.type === 'event').map(([, event]) => event);
  const countOK = events.length === 2;
  const idsOK = new Set(eventIds).size === 2 && events.every(e => eventIds.includes(e.event_id));
  const scopesOK = events.map(e => e.tags?.lab_case).sort().join(',') === 'alpha,beta';
  const scrubbed = !JSON.stringify(envelopes).includes(marker);
  const passed = flushed && countOK && idsOK && scopesOK && scrubbed;
  console.log(JSON.stringify({
    status: passed ? 'SDK_MEMORY_PASS' : 'SDK_MEMORY_FAIL',
    sdk: Sentry.SDK_VERSION, events: events.length,
    checks: { flushed, countOK, idsOK, scopesOK, scrubbed },
    serverIngestionVerified: false,
  }, null, 2));
  if (!passed) process.exitCode = 1;
} finally {
  await Sentry.close(2000);
}
