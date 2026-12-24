import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowRight, Sparkles, Check, ChevronRight, FileText, Files, FolderOpen,
  History, LogOut, MessageSquarePlus, Moon, PanelLeft, Paperclip, Plus,
  RefreshCw, Scale, Search, Settings, Sun, Trash2, X
} from 'lucide-react';
import '@fontsource-variable/manrope/index.css';
import '@fontsource/instrument-serif/latin-400-italic.css';
import './style.css';
import Welcome, { Brand, DisplayControls } from './Welcome';
import Scene from './Scene';
import Research from './Research';

const api = (path, options) => window.mikashara.request(path, options);
const navigation = [
  ['dashboard', MessageSquarePlus, 'Ask Mikashara'],
  ['cases', FolderOpen, 'Cases'],
  ['library', Files, 'Documents'],
  ['statutes', Scale, 'Statute explorer'],
  ['history', History, 'History'],
  ['settings', Settings, 'Settings']
];
const blankCase = { name: '', description: '' };

function Dialog({ title, close, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} aria-label={title} onCancel={close} onClick={e => {
    if (e.target === ref.current) close();
  }}>
    <section>
      <div className="row"><h2>{title}</h2><button onClick={close} title="Close"><X/></button></div>
      {children}
    </section>
  </dialog>;
}

function App() {
  const [theme, setTheme] = useState(localStorage.theme || 'dark');
  const [paused, setPaused] = useState(localStorage.motion === 'off');
  const [user, signIn] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.theme = theme;
    localStorage.motion = paused ? 'off' : 'on';
  }, [theme,paused]);
  async function run(label, action) {
    setBusy(label);
    setError('');
    setNotice('');
    try { await action(); }
    catch (err) { setError(err.message || String(err)); }
    finally { setBusy(''); }
  }
  const display = {theme,setTheme,paused,setPaused};
  if (!user) return <Welcome {...display} {...{run,error,signIn}} pending={!!busy}/>;
  return <Workspace {...display} {...{user,busy,run,error,notice,setError,setNotice}} logout={() => {
    setNotice('');
    setError('');
    signIn('');
  }}/>;
}

function Workspace({ user, theme, setTheme, paused, setPaused, busy, run, error, notice, setError, setNotice, logout }) {
  const [page, setPage] = useState('dashboard');
  const [collapsed, collapse] = useState(false);
  const [modal, setModal] = useState('');
  const [filter, filterBy] = useState('');
  const [cases, setCases] = useState([]);
  const [selected, select] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [history, setHistory] = useState([]);
  const [models, setModels] = useState(null);
  const [health, setHealth] = useState(null);
  const [matter, setMatter] = useState(blankCase);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState(null);
  const [includeLaw, setIncludeLaw] = useState(true);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [provision, setProvision] = useState('');
  const [matches, setMatches] = useState(null);
  const [detail, setDetail] = useState(null);
  const [restricted, restrict] = useState(false);
  const request = (path,opts) => api(path + (path.includes('?') ? '&' : '?') + 'username=' + encodeURIComponent(user),opts);
  const post = body => ({ method:'POST', body });
  const active = cases.find(c => c.id === selected);
  const label = navigation.find(([id]) => id === page)[2];
  const ready = health?.ollama?.connected && health.ollama.llm_available && health.ollama.embed_available;
  const title = !health ? 'Checking AI' : ready ? 'AI ready' : health.ollama?.connected ? 'Models needed' : 'Ollama offline';
  const navTo = id => {
    setPage(id);
    setError('');
    setNotice('');
    setModal('');
  };
  function selectCase(id) {
    if (selected !== id) {
      setDocuments([]);
      setAnswer(null);
      setMatches(null);
      select(id);
    }
  }
  function newMatter() {
    setError('');
    setModal('case');
  }
  function checkHealth() {
    return api('/health').then(setHealth).catch(() => setHealth(null));
  }
  async function refresh() {
    const list = await request('/cases');
    setCases(list);
    if (selected && !list.some(c => c.id === selected)) selectCase(null);
    else if (!selected && list.length) select(list[0].id);
    setHistory(await request('/history'));
  }
  useEffect(() => {
    run('load', async () => {
      await refresh();
      setModels(await api('/settings/models'));
    });
    checkHealth();
    const timer = setInterval(checkHealth, 30000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    let current = true;
    if (selected) request('/cases/' + selected + '/documents')
      .then(rows => { if (current) setDocuments(rows); })
      .catch(e => { if (current) setError(e.message); });
    return () => { current = false; };
  }, [selected]);
  useEffect(() => {
    function shortcut(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !busy && !modal) {
        e.preventDefault();
        filterBy('');
        setModal('search');
      }
    }
    window.addEventListener('keydown',shortcut);
    return () => window.removeEventListener('keydown',shortcut);
  }, [busy,modal]);

  async function syncDocs() {
    setDocuments(await request('/cases/' + selected + '/documents'));
    await refresh();
  }
  function createCase(e) {
    e.preventDefault();
    run('create', async () => {
      if (!matter.name.trim()) throw Error('Enter a case name.');
      const created = await request('/cases',post({...matter,name:matter.name.trim()}));
      setMatter(blankCase);
      setModal('');
      selectCase(created.id);
      setPage('library');
      await refresh();
    });
  }
  function upload(file) {
    if (!file || busy) return;
    if (!selected) return newMatter();
    run('upload', async () => {
      if (!/\.pdf$/i.test(file.name)) throw Error('Select a PDF file.');
      if (file.size > 50*1024*1024) throw Error('Choose a PDF under 50 MB.');
      const bytes = new Uint8Array(await file.arrayBuffer());
      try {
        await request('/upload?case_id=' + selected, {method:'POST',file:{name:file.name,bytes}});
        setNotice(file.name + ' added to ' + active.name);
      } finally { await syncDocs(); }
    });
  }
  function ask(e) {
    e.preventDefault();
    if (!question.trim() || busy) return;
    if (!active) return newMatter();
    if (!active.document_count) {
      navTo('library');
      setNotice('Add a PDF to answer your question. Your draft is saved.');
      return;
    }
    run('ask', async () => {
      const result = await request('/query',post({question:question.trim(),case_id:selected,include_statutes:includeLaw}));
      setAnswer({...result,question});
      setQuestion('');
      await refresh();
    });
  }
  function remove(type,id) {
    if (!confirm(type === 'cases' ? 'Delete this case, its documents and history?' : 'Delete this document?')) return;
    run('delete',async () => {
      await request('/' + type + '/' + id,{method:'DELETE'});
      setAnswer(null);
      setMatches(null);
      if (type === 'cases') await refresh();
      else await syncDocs();
    });
  }
  function openDoc(id) {
    run('read', async () => {
      setDetail(await request('/documents/' + id));
      setModal('file');
    });
  }
  function openHistory(row) {
    selectCase(row.case_id);
    setQuestion('');
    setAnswer(row);
    navTo('dashboard');
  }
  function searchLaw(e) {
    e.preventDefault();
    run('law', async () => {
      setMatches(null);
      setResults(await api('/statutes/search?query=' + encodeURIComponent(query)));
    });
  }
  function compare(e) {
    e.preventDefault();
    run('compare', async () => {
      const res = await request('/statutes/cross-reference',post({statute_text:provision,case_id:selected}));
      setMatches(res.matches);
    });
  }
  function save(e) {
    e.preventDefault();
    run('save',async () => {
      await api('/settings/models',post({llm_model:models.llm_model,embed_model:models.embed_model}));
      setModels(await api('/settings/models'));
      await checkHealth();
      setNotice('Models saved for this session.');
    });
  }
  const jump = [
    ...navigation.map(([id,Icon,name]) => [Icon,name,() => navTo(id)]),
    [Plus, 'New case', newMatter],
    ...cases.map(c => [FolderOpen,c.name,() => { selectCase(c.id); navTo('library'); }])
  ].filter(([,name]) => name.toLowerCase().includes(filter.trim().toLowerCase()));
  const caseSelect = <select aria-label="Current case" disabled={!!busy} value={selected || ''} onChange={e => selectCase(Number(e.target.value))}>
    {!active && <option value="">Choose a case</option>}
    {cases.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
  </select>;
  const picker = <input type="file" hidden accept=".pdf,application/pdf" disabled={!!busy || !active}
    onChange={e => { upload(e.target.files[0]); e.target.value=''; }}/>;
  const alert = (error || notice) && <div className="alert" role={error ? 'alert' : 'status'}>
    {error || notice}<button title="Dismiss" onClick={() => { setError('');setNotice(''); }}><X/></button>
  </div>;

  return <div className={'desk' + (collapsed ? ' compact' : '')}>
    <aside>
      <div className="row"><Brand/><button title="Toggle sidebar" onClick={() => collapse(!collapsed)}><PanelLeft/></button></div>
      <button className="new" disabled={!!busy} onClick={() => { setAnswer(null); setQuestion(''); navTo('dashboard'); }}><Plus/><span>New question</span></button>
      <nav>{navigation.slice(1,-1).map(([id, Icon, name]) =>
        <button key={id} title={name} className={page === id ? 'active' : ''} onClick={() => navTo(id)}><Icon/><span>{name}</span></button>)}</nav>
      <div className="recent">
        <div className="row">Recent cases<button title="New case" disabled={!!busy} onClick={newMatter}><Plus/></button></div>
        {cases.slice(0,7).map(c => <button key={c.id} disabled={!!busy} title={c.name} className={selected === c.id ? 'current' : ''}
          onClick={() => { selectCase(c.id); navTo('dashboard'); }}><i/>{c.name}</button>)}
        {!cases.length && <button disabled={!!busy} onClick={newMatter}>Create your first case</button>}
      </div>
      <div className="spacer"/>
      <button title="Settings" onClick={() => navTo('settings')}><Settings/><span>Settings</span></button>
      <button className="person" title="Sign out" disabled={!!busy} onClick={logout}>
        <b>{user[0].toUpperCase()}</b><span>{user}<small>Sign out</small></span><LogOut/>
      </button>
    </aside>
    <main className={page === 'dashboard' ? 'home' : ''}>
      {page === 'dashboard' && <Scene paused={paused}/>}
      <header>
        <button className="home-link" onClick={() => navTo('dashboard')}><Sparkles/>Workspace</button>
        {page !== 'dashboard' && <><ChevronRight/>{label}</>}
        <div className="tools">
          <button disabled={!!busy} title="Search cases and tools" onClick={() => { filterBy(''); setModal('search'); }}><Search/><kbd>Ctrl K</kbd></button>
          <DisplayControls {...{theme,setTheme,paused,setPaused}}/>
          <button className={'status' + (ready ? ' ready' : '')} onClick={() => navTo('settings')}><i/>{title}</button>
        </div>
      </header>
      {modal !== 'case' && alert}
      {busy && <div className="progress" role="status">{busy === 'ask' ? 'Reading case sources…' : busy === 'upload' ? 'Indexing PDF…' : 'Working…'}</div>}
      <div className="view" key={page}>
        {page === 'dashboard' && <Research {...{user,cases,active,selectCase,newMatter,paused,busy,upload,
          question,setQuestion,answer,models,includeLaw,setIncludeLaw}} submit={ask} go={navTo} clear={() => setAnswer(null)}/>}
        {page === 'cases' && <>
          <div className="row"><h1>Cases</h1><button className="primary" onClick={newMatter}><Plus/>New case</button></div>
          <div className="grid">
            {cases.map(c => <article key={c.id} className="panel matter">
              <div className="row"><FolderOpen/><button title="Delete case" disabled={!!busy} onClick={() => remove('cases',c.id)}><Trash2/></button></div>
              <h3>{c.name}</h3><p>{c.description}</p>
              <div className="row"><small>{c.document_count} PDFs</small>
                <button className="link" disabled={!!busy} onClick={() => { selectCase(c.id); navTo('library'); }}>Open case<ArrowRight/></button>
              </div>
            </article>)}
          </div>
          {!cases.length && <button className="drop" onClick={newMatter}><FolderOpen/>Create your first case</button>}
        </>}
        {page === 'library' && <>
          <div className="row"><h1>Documents</h1><button className="secondary" onClick={newMatter}><Plus/>New case</button></div>
          {!active ? <button className="drop" onClick={newMatter}><FolderOpen/>Create a case to add PDFs</button> : <>
            <div className="row">{caseSelect}<button className="link" onClick={() => navTo('dashboard')}>Ask about this case<ArrowRight/></button></div>
            <label className="drop" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); upload(e.dataTransfer.files[0]); }}>
              <Paperclip/>{busy === 'upload' ? 'Indexing…' : 'Drop a PDF here or click to browse'}{picker}
            </label>
            {documents.map(d => <div className="item" key={d.id}>
              <FileText/><button onClick={() => openDoc(d.id)} disabled={!!busy}>{d.filename}<small>{d.page_count} pages · {d.chunk_count} passages</small></button>
              <button title="Delete document" disabled={!!busy} onClick={() => remove('documents',d.id)}><Trash2/></button>
            </div>)}
          </>}
        </>}
        {page === 'statutes' && <>
          <h1>Statute explorer</h1>
          <p>Search the sample excerpts. Check the current official text before use.</p>
          <form className="row" onSubmit={searchLaw}>
            <input required placeholder="Search by topic or provision" value={query} onChange={e => setQuery(e.target.value)}/>
            <button className="primary" disabled={!!busy}><Search/>Search</button>
          </form>
          <div className="split">
            <section>
              {results?.map(s => <article className="panel" key={s.statute_id}>
                <small>{s.act_name} · {s.section}</small><h3>{s.title}</h3><p>{s.content}</p>
                <button className="link" onClick={() => { setProvision(s.content); setMatches(null); }}>Use for comparison<ArrowRight/></button>
              </article>)}
              {results?.length === 0 && <p>No matching provisions.</p>}
            </section>
            <section>
              <form className="panel" onSubmit={compare}>
                <h3>Compare with case files</h3>
                <label>Provision<textarea required rows={5} value={provision} placeholder="Paste text or choose a search result" onChange={e => {setProvision(e.target.value);setMatches(null);}}/></label>
                <label>Case{caseSelect}</label>
                <button className="secondary" disabled={!!busy || !active}>Find related passages</button>
              </form>
              {matches?.length === 0 && <p>No matching passages.</p>}
              {matches?.map((m,i) => <article className="panel" key={i}><strong>{m.filename} · Page {m.page_number}</strong><p>{m.chunk_text}</p></article>)}
            </section>
          </div>
        </>}
        {page === 'history' && <>
          <div className="row"><h1>History</h1><label className="inline"><input type="checkbox" checked={restricted} disabled={!active} onChange={e => restrict(e.target.checked)}/>Current case only</label></div>
          {history.filter(h => !restricted || !active || h.case_id === selected).map(h =>
            <div className="item" key={h.id}><History/><button onClick={() => openHistory(h)} disabled={!!busy}>
              {h.question}<small>{cases.find(c => c.id === h.case_id)?.name} · {new Date(h.timestamp).toLocaleString()}</small>
            </button><ChevronRight/></div>)}
          {!history.some(h => !restricted || !active || h.case_id === selected) && <p>Saved questions and answers will appear here.</p>}
        </>}
        {page === 'settings' && <>
          <h1>Settings</h1>
          <div className="split"><section className="panel"><h3>Appearance</h3>
            <div className="themes">{[['dark',Moon],['light',Sun]].map(([name,Icon]) =>
              <button key={name} aria-pressed={name===theme} onClick={() => setTheme(name)}><Icon/>{name}{name===theme && <Check/>}</button>)}</div>
            <label className="inline"><input type="checkbox" checked={!paused} onChange={e => setPaused(!e.target.checked)}/>Animate the workspace</label>
          </section>
          <form className="panel" onSubmit={save}>
            <div className="row"><h3>Local AI</h3><button type="button" title="Refresh connection" disabled={!!busy} onClick={() => run('check',async () => {setModels(await api('/settings/models'));await checkHealth();})}><RefreshCw/></button></div>
            <p>{ready ? 'Ollama connected' : 'Start Ollama and install the selected models to index PDFs and ask questions.'}</p>
            {[['llm_model','Chat model'],['embed_model','Embedding model']].map(([key,name]) =>
              <label key={key}>{name}<input required list="installed" value={models?.[key] || ''} onChange={e => setModels({...models,[key]:e.target.value})}/></label>)}
            <datalist id="installed">{models?.ollama?.models?.map(name => <option key={name} value={name}/>)}</datalist>
            <button className="primary" disabled={!!busy}>Save models</button>
          </form></div>
        </>}
      </div>
    </main>
    {modal === 'case' && <Dialog title="New case" close={() => setModal('')}>
      <form onSubmit={createCase}>
        <label>Case name<input autoFocus required placeholder="Lease review" value={matter.name} onChange={e => setMatter({...matter,name:e.target.value})}/></label>
        <label>Description (optional)<textarea rows={3} value={matter.description} onChange={e => setMatter({...matter,description:e.target.value})}/></label>
        {alert}<button className="primary" disabled={!!busy}>Create case<ArrowRight/></button>
      </form>
    </Dialog>}
    {modal === 'file' && <Dialog title={detail.filename} close={() => setModal('')}><pre>{detail.extracted_text || 'No readable text found.'}</pre></Dialog>}
    {modal === 'search' && <Dialog title="Quick search" close={() => setModal('')}>
      <input autoFocus aria-label="Search" placeholder="Find a tool or case" value={filter} onChange={e => filterBy(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter') jump[0]?.[2](); }}/>
      {jump.map(([Icon,name,action],i) => <button className="jump" key={i} onClick={action}><Icon/>{name}</button>)}
      {!jump.length && <p>No matching cases or tools.</p>}
    </Dialog>}
  </div>;
}

createRoot(document.getElementById('root')).render(<App/>);
