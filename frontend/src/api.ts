export const SHORT_BASE = import.meta.env.DEV ? 'http://localhost:8000' : '';

export type Link = {
  code: string;
  url: string;
  clicks: number;
};

export type StatRow = { name: string; count: number };
export type StatField = 'country' | 'browser' | 'os' | 'device' | 'referrer';
export type Visit = Record<StatField, string> & { at: string };
export type Stats = { top: Record<StatField, StatRow[]>; recent: Visit[] };

export async function getStats(code: string): Promise<Stats> {
  const res = await fetch(`/api/links/${code}/stats`);
  return res.json();
}

export async function getLinks(): Promise<Link[]> {
  const res = await fetch('/api/links');
  return res.json();
}

export async function createLink(url: string): Promise<Link> {
  const res = await fetch('/api/links', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) throw new Error('Invalid URL');
  return res.json();
}

export async function deleteLink(code: string): Promise<void> {
  await fetch(`/api/links/${code}`, { method: 'DELETE' });
}
