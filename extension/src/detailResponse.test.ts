import { describe, expect, it } from 'vitest';
import { DetailDispatchError, detailDispatchFailure, formatDetailFailureForRun, normalizeDetailExtractionResponse } from './detailResponse';

const context = {
  statusUrl: 'https://x.com/MitchellKeller_/status/2103195524778356827?ref=private',
  tabUrl: 'https://x.com/MitchellKeller_/status/2103195524778356827?token=private',
  expectThread: true,
  stage: 'response_validation',
};

describe('temporary X detail response diagnostics', () => {
  it('identifies a missing worker response and strips URL query data', () => {
    const result = normalizeDetailExtractionResponse(undefined, context);

    expect(result).toMatchObject({
      ok: false,
      error: {
        code: 'DETAIL_RESPONSE_MISSING',
        message: 'The temporary X detail tab returned no response to the extraction request.',
      },
    });
    expect(JSON.parse(result.error!.technical_context!)).toMatchObject({
      stage: 'response_validation',
      status_url: 'https://x.com/MitchellKeller_/status/2103195524778356827',
      tab_url: 'https://x.com/MitchellKeller_/status/2103195524778356827',
      expect_thread: true,
      response_type: 'undefined',
    });
    expect(result.error!.technical_context).not.toContain('private');
  });

  it('preserves a specific completeness error and carries its code/context into the run error', () => {
    const result = normalizeDetailExtractionResponse({
      ok: false,
      error: {
        code: 'DETAIL_EXTRACTION_FAILED',
        message: 'Thread 2103195524778356827 has 1 mounted post, but no verified end-of-thread signal.',
      },
    }, context);

    expect(result).toMatchObject({
      ok: false,
      error: {
        code: 'DETAIL_EXTRACTION_FAILED',
        message: 'Thread 2103195524778356827 has 1 mounted post, but no verified end-of-thread signal.',
      },
    });
    const runError = formatDetailFailureForRun(result.error);
    expect(runError).toContain('Thread 2103195524778356827 has 1 mounted post');
    expect(runError).toContain('detail_code=DETAIL_EXTRACTION_FAILED');
    expect(runError).toContain('response_error_code');
    expect(runError).toContain('expect_thread');
  });

  it('classifies a non-error response shape as malformed with observable response keys', () => {
    const result = normalizeDetailExtractionResponse({ data: null }, context);

    expect(result).toMatchObject({ ok: false, error: { code: 'DETAIL_RESPONSE_MALFORMED' } });
    expect(JSON.parse(result.error!.technical_context!)).toMatchObject({
      response_type: 'object',
      response_keys: ['data'],
    });
  });

  it('does not persist query strings from dispatch exceptions', () => {
    const result = detailDispatchFailure(
      new Error('Injection failed for https://x.com/user/status/123?token=secret-value'),
      { ...context, stage: 'inject_content_script' }
    );
    const runError = formatDetailFailureForRun(result.error);

    expect(runError).toContain('Temporary X detail dispatch failed: Injection failed for https://x.com/user/status/123 (stage inject_content_script, code detail_dispatch_failed).');
    expect(runError).toContain('detail_code=DETAIL_MESSAGE_FAILED');
    expect(runError).toContain('inject_content_script');
    expect(runError).toContain('dispatch_error_name');
    expect(runError).toContain('dispatch_error_message');
    expect(runError).toContain('Injection failed for https://x.com/user/status/123');
    expect(runError).not.toContain('?token=');
    expect(runError).not.toContain('secret-value');
  });
});


describe('detail identity contract', () => {
  it('rejects a successful-looking response for a different canonical post', () => {
    const response = normalizeDetailExtractionResponse({ok:true,data:{record:{kind:'tweet',tweet_id:'wrong'}}}, {...context,expectThread:false});
    expect(response).toMatchObject({ok:false,error:{code:'DETAIL_RESPONSE_MALFORMED'}});
  });
  it('requires a requested thread member and accepts a fully identified tweet', () => {
    const id = '2103195524778356827';
    expect(normalizeDetailExtractionResponse({ok:true,data:{record:{kind:'thread',members:[{tweet_id:id}]}}},context).ok).toBe(true);
    expect(normalizeDetailExtractionResponse({ok:true,data:{record:{kind:'thread',members:[]}}},context).ok).toBe(false);
    expect(normalizeDetailExtractionResponse({ok:true,data:{record:{kind:'tweet',tweet_id:id}}},{...context,expectThread:false}).ok).toBe(true);
  });
});

describe('typed dispatch outcomes (A.1 Pattern 2)', () => {
  it('names the cause and stage instead of only where it died', () => {
    const result = detailDispatchFailure(
      new DetailDispatchError('detail_tab_never_created', 'The browser did not return an ID for the temporary detail tab.', { retryable: true, stage: 'create_tab' }),
      { ...context, stage: 'response_validation' }
    );
    const facts = JSON.parse(result.error!.technical_context!);

    expect(result.error!.message).toContain('detail_tab_never_created');
    expect(result.error!.message).toContain('The browser did not return an ID');
    expect(facts).toMatchObject({ cause_code: 'detail_tab_never_created', retryable: true, stage: 'create_tab' });
  });

  it('marks a permanent cause as not retryable', () => {
    const result = detailDispatchFailure(
      new DetailDispatchError('document_identity_unverified', 'Could not verify the X document identity.', { retryable: false }),
      context
    );
    expect(JSON.parse(result.error!.technical_context!)).toMatchObject({ cause_code: 'document_identity_unverified', retryable: false });
  });

  it('still maps a shared timeout message to a cause code', () => {
    const result = detailDispatchFailure(
      new Error('The temporary X detail tab did not finish extraction within 40 online seconds.'),
      { ...context, stage: 'initial_send' }
    );
    expect(JSON.parse(result.error!.technical_context!)).toMatchObject({ cause_code: 'detail_extraction_timeout', stage: 'initial_send' });
  });
});
