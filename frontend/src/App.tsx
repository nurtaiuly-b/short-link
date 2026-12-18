import { useEffect, useState, type FormEvent } from 'react';
import { FaGithub } from 'react-icons/fa';
import { getLinks, createLink, deleteLink, getStats, SHORT_BASE, type Link, type Stats } from './api.ts';

const regions = new Intl.DisplayNames(['en'], { type: 'region' });
const countryName = (code: string) => (/^[A-Z]{2}$/.test(code) ? regions.of(code) ?? code : code);

export default function App() {
  const [links, setLinks] = useState<Link[]>([]);
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');
  const [copied, setCopied] = useState('');
  const [stats, setStats] = useState<{ code: string; data: Stats } | null>(null);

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

  async function toggleStats(code: string) {
    setStats(stats?.code === code ? null : { code, data: await getStats(code) });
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
              <button onClick={() => toggleStats(l.code)} className="links__clicks">
                {l.clicks} {l.clicks === 1 ? 'click' : 'clicks'}
              </button>
              <button onClick={() => copy(l.code)} className="links__copy">
                {copied === l.code ? 'Copied!' : 'Copy'}
              </button>
              <button onClick={() => remove(l.code)} className="links__delete">Delete</button>
              {stats?.code === l.code && (
                <div className="stats">
                  <dl className="stats__top">
                    {Object.entries(stats.data.top).map(([field, rows]) => (
                      <div key={field} className="stats__group">
                        <dt className="stats__title">{field}</dt>
                        {rows.length === 0 && <dd className="stats__row">—</dd>}
                        {rows.map(r => (
                          <dd key={r.name} className="stats__row">
                            <span className="stats__name">{field === 'country' ? countryName(r.name) : r.name}</span>
                            <span>{r.count}</span>
                          </dd>
                        ))}
                      </div>
                    ))}
                  </dl>
                  {stats.data.recent.length > 0 && (
                    <ul className="stats__recent">
                      {stats.data.recent.map(v => (
                        <li key={v.at} className="stats__visit">
                          <time dateTime={v.at} className="stats__time">{new Date(v.at).toLocaleString()}</time>
                          <span className="stats__name">
                            {countryName(v.country)} · {v.browser}, {v.os} · {v.device} · {v.referrer}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>

        {links.length === 0 && <p className="app__empty">No links yet</p>}
      </div>

      <footer className="footer">
        <p>Practice project for DevOps automation: Docker, CI/CD, GitHub Actions.</p>
        <p>Short link visits are counted anonymously: country, browser, device and referrer. No IPs are stored.</p>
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
