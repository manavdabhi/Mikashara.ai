import React, { useRef, useState } from 'react';
import {
  ArrowUp, ArrowUpRight, Paperclip, FolderOpen, ChevronDown, Check, Plus,
  FileText, ListChecks, CalendarDays, BookOpen, Scale, X, LoaderCircle
} from 'lucide-react';
import Scene from './Scene';

const prompts = [
  [FileText, 'Summarize', 'Summarize the main facts and terms. Cite the relevant pages.'],
  [CalendarDays, 'Find deadlines', 'Which dates, notice periods and deadlines are specified? Cite the relevant pages.'],
  [ListChecks, 'Review obligations', 'List the obligations of each party and cite the relevant clauses.']
];

export function Sources({ result }) {
  const refs = result.citations || result;
  return <>
    {refs.document_citations?.map((source, index) =>
      <details key={'doc'+index}>
        <summary><FileText/>{source.filename} · Page {source.page_number}</summary>
        <p>{source.chunk_text}</p>
      </details>)}
    {refs.statute_citations?.map((source, index) =>
      <details key={'act'+index}>
        <summary><Scale/>{source.act_name} · {source.section}</summary>
        <p>{source.content}</p>
      </details>)}
  </>;
}

export default function Research({ user, cases, active, selectCase, newMatter, go, paused,
    busy, upload, question, setQuestion, submit, answer, clear, models, includeLaw, setIncludeLaw }) {
  const [menu, setMenu] = useState(false);
  const field = useRef(null);
  const file = useRef(null);
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  const waiting = busy === 'ask';
  const needsFile = active && !active.document_count;
  function chooseFile() {
    if (!active) return newMatter();
    file.current.click();
  }
  return <div className={'research' + (answer ? ' answered' : '')}
    onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); if (!busy) upload(e.dataTransfer.files[0]); }}>
    <div className="prompt-zone">
      {!answer && <>
        <Scene orb working={!!busy} paused={paused}/>
        <h1>{greeting}, <em>{user}</em></h1>
        <p className="subtitle">{waiting ? 'Reviewing your sources…' : busy === 'upload' ? 'Indexing your PDF…' : 'What would you like to research?'}</p>
      </>}
      {answer && <article className="reading">
        <button className="link" onClick={clear}><Plus/>New question</button>
        <h2>{answer.question}</h2>
        <div className="prose">{answer.answer}</div>
        <Sources result={answer}/>
        <small>Check the cited passages and current law before relying on this answer.</small>
      </article>}
      <form className="composer" onSubmit={submit}>
        <textarea aria-label="Question" rows={2} value={question} ref={field} disabled={!!busy}
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              e.currentTarget.form.requestSubmit();
            }
          }}
          onChange={e => setQuestion(e.target.value)} placeholder="Ask about a document, clause, or case…"/>
        <div className="compose-actions">
          <input hidden ref={file} type="file" accept=".pdf,application/pdf" onChange={e => {
            upload(e.target.files[0]);
            e.target.value = '';
          }}/>
          <button type="button" title="Add PDF to case" disabled={!!busy} onClick={chooseFile}><Paperclip/></button>
          <div className="picker">
            <button type="button" aria-expanded={menu} disabled={!!busy} onClick={() => setMenu(!menu)}>
              <FolderOpen/><span>{active?.name || 'Choose case'}</span><ChevronDown size={14}/>
            </button>
            {menu && <>
              <div className="catch" onClick={() => setMenu(false)}/>
              <div className="dropdown">
                {cases.map(c => <button type="button" key={c.id} onClick={() => { selectCase(c.id); setMenu(false); }}>
                  <span>{c.name}</span>{c.id === active?.id && <Check/>}
                </button>)}
                <button type="button" onClick={() => { setMenu(false); newMatter(); }}><Plus/>New case</button>
              </div>
            </>}
          </div>
          <button type="button" aria-pressed={includeLaw} className="law" disabled={!!busy} onClick={() => setIncludeLaw(!includeLaw)} title="Include statute excerpts in answers"><Scale/>Statutes</button>
          <span className="spacer"/>
          <button type="button" className="model" title="Model settings" onClick={() => go('settings')}>{models?.llm_model || 'Local model'}<ChevronDown size={14}/></button>
          <button className="send" aria-label="Send question" disabled={!!busy || !question.trim()}>{busy ? <LoaderCircle className="spin"/> : <ArrowUp/>}</button>
        </div>
      </form>
      {needsFile && <button className="link add-source" disabled={!!busy} onClick={chooseFile}><Plus/>Add the first PDF to {active.name}</button>}
      <div className="suggestions">{prompts.map(([Icon,label,example]) =>
        <button key={label} disabled={!!busy} onClick={() => { setQuestion(example); field.current.focus(); }}><Icon/>{label}</button>)}
        <button onClick={() => go('statutes')}><BookOpen/>Explore statutes<ArrowUpRight size={14}/></button>
      </div>
    </div>
  </div>;
}
