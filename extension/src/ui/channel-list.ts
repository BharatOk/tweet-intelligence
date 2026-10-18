import type { ApiClient, ChannelItem } from '../api';

/** Keep the paged API while exposing one complete, verified list to UI callers. */
export async function readAllChannels(api: Pick<ApiClient, 'getChannels'>): Promise<ChannelItem[]> {
  const pageSize = 50;
  const result: ChannelItem[] = [];
  const seen = new Set<string>();
  for (let offset = 0; ; ) {
    const response = await api.getChannels(pageSize, offset);
    if (!response.ok || !response.data) throw new Error(response.error?.message || 'Could not read tracked channels.');
    const data = response.data;
    const page: ChannelItem[] = Array.isArray(data) ? data : data.channels;
    const total = Array.isArray(data) ? undefined : data.total;
    if (!Array.isArray(page)) throw new Error('Tracked channel list has an invalid response.');
    if (!page.length) {
      if (typeof total === 'number' && total > offset) throw new Error('Tracked channel list is incomplete. Retry loading it.');
      return result;
    }
    for (const channel of page) {
      if (!channel?.channel_id || seen.has(channel.channel_id)) {
        throw new Error('Tracked channels changed while loading. Retry the channel list.');
      }
      seen.add(channel.channel_id);
      result.push(channel);
    }
    offset += page.length;
    if (page.length < pageSize && !(typeof total === 'number' && total > offset)) return result;
  }
}
