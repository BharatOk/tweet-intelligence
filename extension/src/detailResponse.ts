import type { ExtensionResponse } from './messages';

export type DetailDispatchContext = {
  statusUrl: string;
  tabUrl?: string;
  expectThread: boolean;
  stage: string;
};

/**
 * Pattern 2 (Littlebird, 2026-11-18): a dispatch failure must name its cause, not
 * just the stage it died in. The old protocol threw `Error`s whose message embedded
 * a stage string, so an operator learned "it died during initial_send" and nothing
 * about why - which is how OF-166 became a whole failure class.
 *
 * `code` is the machine-readable cause; `stage` stays as evidence, never as the
 * diagnosis.
 */
export class DetailDispatchError extends Error {
  readonly code: string;
  readonly cause: string;
  readonly retryable: boolean;
  readonly stage?: string;

  constructor(code: string, cause: string, options: { retryable?: boolean; stage?: string } = {}) {
    super(cause);
    this.name = 'DetailDispatchError';
    this.code = code;
    this.cause = cause;
    this.retryable = options.retryable === true;
    this.stage = options.stage;
  }
}

function safeUrlPath(value?: string): string | undefined {
  if (typeof value !== 'string' || !value) return undefined;
  try {
    const url = new URL(value);
    return `${url.origin}${url.pathname}`.slice(0, 300);
  } catch {
    return value.split(/[?#]/, 1)[0].slice(0, 300);
  }
}

/** Never let a cause sentence carry a URL query string into a stored run error. */
function redactUrls(value: string): string {
  return value.replace(/https?:\/\/[^\s"'<>]+/g, (url) => safeUrlPath(url) || '[URL redacted]');
}

function responseFacts(response: any): Record<string, unknown> {
  const type = response === null ? 'null' : typeof response;
  const keys = response && (type === 'object' || type === 'function')
    ? Object.keys(response).slice(0, 12)
    : [];
  return {
    response_type: type,
    response_keys: keys,
    response_ok: typeof response?.ok === 'boolean' ? response.ok : undefined,
    response_error_code: typeof response?.error?.code === 'string' ? response.error.code.slice(0, 80) : undefined,
  };
}

function dispatchErrorFacts(error: unknown): Record<string, string> {
  const candidate = error as { name?: unknown; message?: unknown } | null;
  const errorName = typeof candidate?.name === 'string' ? candidate.name : 'Error';
  const rawMessage = typeof candidate?.message === 'string' ? candidate.message : '';
  const safeMessage = rawMessage.replace(/https?:\/\/[^\s"'<>]+/g, (value) => safeUrlPath(value) || '[URL redacted]');
  return {
    dispatch_error_name: errorName.slice(0, 80),
    dispatch_error_message: safeMessage.slice(0, 500),
  };
}

function diagnosticContext(context: DetailDispatchContext, response: any, stage = context.stage, dispatchError?: unknown): string {
  return JSON.stringify({
    stage,
    status_url: safeUrlPath(context.statusUrl),
    tab_url: safeUrlPath(context.tabUrl),
    expect_thread: context.expectThread,
    ...responseFacts(response),
    ...(dispatchError === undefined ? {} : dispatchErrorFacts(dispatchError)),
  });
}

export function normalizeDetailExtractionResponse(
  response: any,
  context: DetailDispatchContext
): ExtensionResponse<{ record: any }> {
  if (response?.ok === true && response.data?.record) {
    const record = response.data.record;
    const requestedId = context.statusUrl.match(/\/status\/(\d+)/)?.[1];
    const nestedThread = record.kind === 'tweet' && record.tweet_id === requestedId && record.content_state === 'complete' &&
      record.quote_tweet_id && (record.quoted_detail?.expect_thread === true &&
        record.quoted_detail.tweet_id === record.quote_tweet_id &&
        record.quoted_detail.status_url?.match(/\/status\/(\d+)(?:[/?#]|$)/)?.[1] === record.quote_tweet_id ||
        record.related_records?.some((child:any) => child.kind === 'thread' && child.coverage_state === 'complete' &&
          child.coverage?.member_detail_verified === true && child.tweet_ids?.includes(record.quote_tweet_id)));
    const valid = context.expectThread
      ? nestedThread || (record.kind === 'thread' && Array.isArray(record.members) &&
        record.members.some((member: any) => member.tweet_id === requestedId))
      : record.kind === 'tweet' && record.tweet_id === requestedId;
    if (valid) return { ok: true, data: { record } };
  }

  const hasContentError = response?.ok === false &&
    typeof response?.error?.message === 'string' && response.error.message.trim().length > 0;
  const missing = response === undefined || response === null;
  const code = hasContentError
    ? (typeof response.error.code === 'string' ? response.error.code : 'DETAIL_EXTRACTION_FAILED')
    : (missing ? 'DETAIL_RESPONSE_MISSING' : 'DETAIL_RESPONSE_MALFORMED');
  const message = hasContentError
    ? response.error.message.trim().slice(0, 1200)
    : missing
      ? 'The temporary X detail tab returned no response to the extraction request.'
      : 'The temporary X detail tab returned a malformed extraction response.';
  const contentContext = typeof response?.error?.technical_context === 'string'
    ? response.error.technical_context.slice(0, 1200)
    : undefined;
  const contextText = diagnosticContext(context, response, hasContentError ? 'content_response' : context.stage);
  return {
    ok: false,
    error: {
      code,
      message,
      technical_context: contentContext ? `${contentContext} | worker=${contextText}` : contextText,
    },
  };
}

export function detailDispatchFailure(
  error: unknown,
  context: DetailDispatchContext
): ExtensionResponse<never> {
  // A typed error carries its own cause and stage. A plain Error is a shared
  // utility's timeout or a cancellation; map the known ones so every dispatch
  // failure still arrives with a machine-readable code rather than a sentence.
  const typed = error instanceof DetailDispatchError ? error : undefined;
  const code = typed?.code || legacyCauseCode(error);
  const stage = typed?.stage || context.stage;
  const retryable = typed ? typed.retryable : true;
  const cause = typed?.cause || (error as { message?: string } | null)?.message || 'The X detail dispatch failed.';
  const facts = {
    ...JSON.parse(diagnosticContext(context, undefined, stage, error)),
    cause_code: code,
    retryable,
  };
  return {
    ok: false,
    error: {
      code: 'DETAIL_MESSAGE_FAILED',
      message: `Temporary X detail dispatch failed: ${redactUrls(cause).slice(0, 500)} (stage ${stage}, code ${code}).`,
      technical_context: JSON.stringify(facts),
    },
  };
}

/** The only string protocol left: messages thrown by shared timeout helpers. */
function legacyCauseCode(error: unknown): string {
  const message = typeof (error as { message?: unknown } | null)?.message === 'string'
    ? (error as { message: string }).message
    : '';
  if (message.includes('message channel closed')) return 'detail_channel_closed';
  if (message.includes('Receiving end does not exist')) return 'detail_receiver_missing';
  if (message.includes('did not finish extraction')) return 'detail_extraction_timeout';
  if (message.includes('did not navigate within')) return 'detail_navigation_timeout';
  if (message.includes('did not register its receiver')) return 'detail_receiver_not_registered';
  if (message.includes('stopped')) return 'detail_cancelled';
  return 'detail_dispatch_failed';
}

export function formatDetailFailureForRun(error: any): string {
  const message = typeof error?.message === 'string' && error.message
    ? error.message
    : 'Temporary X detail extraction failed.';
  const code = typeof error?.code === 'string' ? error.code : 'DETAIL_EXTRACTION_FAILED';
  const context = typeof error?.technical_context === 'string' ? error.technical_context : undefined;
  return `${message.slice(0, 1200)} [detail_code=${code.slice(0, 80)}${context ? `; detail_context=${context.slice(0, 1800)}` : ''}]`;
}
