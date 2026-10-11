import React, {useState} from 'react';
import {ApiClient} from '../../api';

export function AuthorAliasesEditor({api, authorId}: {api: ApiClient; authorId: string}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [text, setText] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  async function load() {
    setOpen(true); setBusy(true); setLoaded(false); setError(''); setSaved(false);
    try {
      const result = await api.getAuthor(authorId);
      if (!result.ok || !result.data) throw new Error(result.error?.message || 'Could not load author aliases.');
      setText(result.data.aliases.join('\n'));
      setName(result.data.name || result.data.handle || authorId); setLoaded(true);
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not load author aliases.'); }
    finally { setBusy(false); }
  }
  async function save() {
    setBusy(true); setError(''); setSaved(false);
    try {
      const aliases = text.split('\n').map(value => value.trim()).filter(Boolean);
      const result = await api.updateAuthorAliases(authorId, aliases);
      if (!result.ok || !result.data) throw new Error(result.error?.message || 'Aliases were not saved.');
      setText(result.data.aliases.join('\n')); setSaved(true);
    } catch (e) { setError(e instanceof Error ? e.message : 'Aliases were not saved.'); }
    finally { setBusy(false); }
  }
  if (!open) return <button type="button" className="btn btn-secondary" onClick={load}>Edit author aliases</button>;
  return <section aria-label="Author aliases" style={{display: 'flex', flexDirection: 'column', gap: 8}}>
    <strong>{name || 'Author aliases'}</strong>
    <label htmlFor="author-aliases">Aliases (one per line)</label>
    <textarea id="author-aliases" className="form-input" rows={3} value={text} disabled={busy || !loaded}
      onChange={event => {setText(event.target.value); setSaved(false);}}/>
    <span>Use up to 50 names or nicknames, 255 characters each. Remove a line to remove its alias.</span>
    {error && <div role="alert">{error}</div>}
    {saved && <div role="status">Author aliases saved.</div>}
    <div style={{display: 'flex', gap: 8}}>
      {loaded ? <button type="button" className="btn btn-primary" disabled={busy} onClick={save}>Save aliases</button>
        : <button type="button" className="btn btn-primary" disabled={busy} onClick={load}>Retry author aliases</button>}
      <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => setOpen(false)}>Cancel aliases</button>
    </div>
  </section>;
}
