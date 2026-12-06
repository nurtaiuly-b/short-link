import { useEffect, useState, type FormEvent } from 'react';
import { FaGithub } from 'react-icons/fa';
import { getLinks, createLink, deleteLink, SHORT_BASE, type Link } from './api.ts';

export default function App() {
  const [links, setLinks] = useState<Link[]>([]);
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');
  const [copied, setCopied] = useState('');

  async function load() {
    setLinks(await getLinks());
  }

  useEffect(() => { load(); }, []);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError('');
    try {
      await createLink(url);
    } catch (err) {
      return setError((err as Error).message);
    }
    setUrl('');
    load();
  }

  async function remove(code: string) {
    await deleteLink(code);
    load();
  }

  async function copy(code: string) {
    const shortUrl = new URL(`${SHORT_BASE}/${code}`, location.href).href;
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(shortUrl);
    } else {
      // navigator.clipboard exists only on HTTPS/localhost; the site is plain HTTP for now
      const ta = document.createElement('textarea');
      ta.value = shortUrl;
      document.body.append(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    setCopied(code);
    setTimeout(() => setCopied(''), 1500);
  }

  return (
    <main className="app">
      <div className="app__container">
        <h1 className="app__title">Shorty</h1>

        <form onSubmit={create} className="form">
          <input
            value={url}
            onChange={e => setUrl(e.target.value)}
            placeholder="https://example.com/long/link"
            aria-label="URL to shorten"
            className="form__input"
          />
          <button className="form__button">Shorten</button>
        </form>
        <p role="alert" className="form__error">{error}</p>

        <ul className="links">
          {links.map(l => (
            <li key={l.code} className="links__item">
              <a href={`${SHORT_BASE}/${l.code}`} className="links__code">{l.code}</a>
              <span className="links__url">{l.url}</span>
              <span className="links__clicks">{l.clicks} {l.clicks === 1 ? 'click' : 'clicks'}</span>
              <button onClick={() => copy(l.code)} className="links__copy">
                {copied === l.code ? 'Copied!' : 'Copy'}
              </button>
              <button onClick={() => remove(l.code)} className="links__delete">Delete</button>
            </li>
          ))}
        </ul>

        {links.length === 0 && <p className="app__empty">No links yet</p>}
      </div>

      <footer className="footer">
        <p>Practice project for DevOps automation: Docker, CI/CD, GitHub Actions.</p>
        <p className="footer__meta">
          Built by Bekzat ·
          <a
            href="https://github.com/nurtaiuly-b/short-link"
            target="_blank"
            rel="noreferrer"
            className="footer__link"
          >
            <FaGithub className="footer__icon" aria-hidden="true" />
            Source on GitHub
          </a>
        </p>
      </footer>
    </main>
  );
}
