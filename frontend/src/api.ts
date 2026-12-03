// shortcut: in dev FastAPI on :8000 does the redirect; behind nginx in Docker this becomes ""
export const SHORT_BASE = 'http://localhost:8000';

// shape of a link as returned by the FastAPI backend
export type Link = {
  code: string;
  url: string;
};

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
