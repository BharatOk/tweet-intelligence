import { ApiClient } from '../api';

export async function retrySource(api: ApiClient, source: string, itemUrl?: string, errorCode?: string) {
  if (errorCode === 'EMBEDDING_FAILED') return api.retryMissingEmbeddings();
  // D-134: the standalone dashboard has no extension worker; retries go over HTTP.
  return api.retryError(source, itemUrl);
}
