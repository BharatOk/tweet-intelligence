import type { ExtensionResponse } from './messages';

export type DetailDispatchContext = {
  statusUrl: string;
  tabUrl?: string;
  expectThread: boolean;
  stage: string;
};

function safeUrlPath(value?: string): string | undefined {
  if (typeof value !== 'string' || !value) return undefined;
  try {
    const url = new URL(value);
    return `${url.origin}${url.pathname}`.slice(0, 300);
  } catch {
    return value.split(/[?#]/, 1)[0].slice(0, 300);
  }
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

function diagnosticContext(context: DetailDispatchContext, response: any, stage = context.stage): string {
  return JSON.stringify({
    stage,
    status_url: safeUrlPath(context.statusUrl),
    tab_url: safeUrlPath(context.tabUrl),
    expect_thread: context.expectThread,
    ...responseFacts(response),
  });
}

export function normalizeDetailExtractionResponse(
  response: any,
  context: DetailDispatchContext
): ExtensionResponse<{ record: any }> {
  if (response?.ok === true && response.data?.record) {
    return { ok: true, data: { record: response.data.record } };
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
  const message = error instanceof Error ? error.message : String(error || 'Unknown browser messaging error.');
  return {
    ok: false,
    error: {
      code: 'DETAIL_MESSAGE_FAILED',
      message: message.slice(0, 1200),
      technical_context: diagnosticContext(context, undefined, context.stage),
    },
  };
}

export function formatDetailFailureForRun(error: any): string {
  const message = typeof error?.message === 'string' && error.message
    ? error.message
    : 'Temporary X detail extraction failed.';
  const code = typeof error?.code === 'string' ? error.code : 'DETAIL_EXTRACTION_FAILED';
  const context = typeof error?.technical_context === 'string' ? error.technical_context : undefined;
  return `${message.slice(0, 1200)} [detail_code=${code.slice(0, 80)}${context ? `; detail_context=${context.slice(0, 1800)}` : ''}]`;
}
