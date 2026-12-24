import { request } from '../api/client';
import { INSTITUTE } from '../api/config';

export async function sendChatMessage({ message, sessionId }) {
  const r = await request('/chat', { body: { institute_slug: INSTITUTE, session_id: sessionId, message } });
  if (typeof r.answer !== 'string' || !r.answer.trim()) throw new Error('Something went wrong on our side. Please try again.');
  return { reply: r.answer, sessionId: r.session_id, suggestions: r.suggestions ?? [], support: r.requires_human_support };
}
