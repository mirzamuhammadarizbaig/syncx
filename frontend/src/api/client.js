import { API_BASE_URL } from './config';

export async function request(path, { body } = {}) {
  let res, data;
  try {
    res = await fetch(API_BASE_URL + path, {
      method: body ? 'POST' : 'GET',
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(30000),
    });
  } catch {
    throw new Error('We can’t reach the server. Check your connection and try again.');
  }
  try { data = await res.json(); } catch { data = null; }
  if (res.status === 429) throw new Error('Too many requests. Please wait a minute and try again.');
  if (res.status === 422) throw new Error('That input wasn’t accepted. Please check it and try again.');
  if (!res.ok || !data?.success) throw new Error('Something went wrong on our side. Please try again.');
  return data;
}
