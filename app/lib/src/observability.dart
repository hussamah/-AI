import 'package:sentry_flutter/sentry_flutter.dart';

/// Removes anything that could contain user text before an event leaves the device.
SentryEvent? scrubEvent(SentryEvent event, Hint hint) {
  if (event.message != null) event.message = SentryMessage('[scrubbed]');
  for (final e in event.exceptions ?? const <SentryException>[]) {
    e.value = '[scrubbed]';
  }
  for (final b in event.breadcrumbs ?? const <Breadcrumb>[]) {
    b.message = null;
    b.data = null;
  }
  final req = event.request;
  if (req != null) {
    event.request = SentryRequest(
      method: req.method,
      url: req.url?.split('?').first,
    );
  }
  // ignore: deprecated_member_use
  event.extra = null;
  event.user = null;
  return event;
}

Breadcrumb? scrubBreadcrumb(Breadcrumb? crumb, Hint hint) {
  crumb?.message = null;
  crumb?.data = null;
  return crumb;
}

void configureSentry(SentryFlutterOptions o, String dsn) {
  o.dsn = dsn;
  o.sendDefaultPii = false;
  o.attachScreenshot = false;
  o.attachViewHierarchy = false;
  o.maxRequestBodySize = MaxRequestBodySize.never;
  o.tracesSampleRate = 0;
  o.beforeSend = scrubEvent;
  o.beforeBreadcrumb = scrubBreadcrumb;
}
