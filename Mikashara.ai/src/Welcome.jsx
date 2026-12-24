import React, { useState } from 'react';
import { ArrowRight, Eye, EyeOff, KeyRound, UserRound, Sun, Moon, Pause, Play, LockKeyhole, FileSearch, Scale, FolderOpen } from 'lucide-react';
import logo from '../assets/logo.png';
import Scene from './Scene';

export function Brand() {
  return <div className="brand"><img src={logo} alt=""/>Mikashara<span>.ai</span></div>;
}

export function DisplayControls({ theme, setTheme, paused, setPaused }) {
  const dark = theme === 'dark';
  return <>
    <button type="button" title={paused ? 'Play animation' : 'Pause animation'} onClick={() => setPaused(!paused)}>
      {paused ? <Play/> : <Pause/>}
    </button>
    <button type="button" title={dark ? 'Light theme' : 'Dark theme'} onClick={() => setTheme(dark ? 'light' : 'dark')}>
      {dark ? <Sun/> : <Moon/>}
    </button>
  </>;
}

const slides = [
  [FolderOpen, 'Case workspace', 'Group PDFs by matter and return to the questions you asked about each case.'],
  [FileSearch, 'Document research', 'Ask a question, then check the cited pages in your documents.'],
  [Scale, 'Statute explorer', 'Search the included legal excerpts and compare a provision with your case files.']
];

export default function Welcome({ theme, setTheme, paused, setPaused, pending, run, error, notice, signIn }) {
  const [signup, setSignup] = useState(false);
  const [visible, setVisible] = useState(false);
  const [slide, setSlide] = useState(0);
  const [Icon, title, detail] = slides[slide];

  function submit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    run('account', async () => {
      const username = data.get('username').trim();
      const password = data.get('password');
      if (!username || !password.trim()) throw Error('Enter a username and password.');
      if (signup && password !== data.get('confirm')) throw Error('Passwords do not match.');
      const options = { method: 'POST', body: { username, password } };
      if (signup) await window.mikashara.request('/api/auth/signup', options);
      const result = await window.mikashara.request('/api/auth/login', options);
      signIn(result.username);
    });
  }

  return <div className="welcome">
    <Scene paused={paused}/>
    <header><Brand/><div className="tools"><DisplayControls {...{theme,setTheme,paused,setPaused}}/></div></header>
    <div className="access">
      <section className="introduction">
        <Scene orb paused={paused} working={pending}/>
        <h1>Your legal research,<br/><em>in one place.</em></h1>
        <div className="preview" key={slide} aria-live="polite">
          <strong><Icon/>{title}</strong><p>{detail}</p>
        </div>
        <div className="dots">{slides.map(([,name],i) =>
          <button key={name} aria-label={name} aria-pressed={slide === i} onClick={() => setSlide(i)}/>
        )}</div>
      </section>
      <section className="account">
        <div className="switch">
          {['Log in','Sign up'].map((label,i) => <button key={label} disabled={pending} aria-pressed={!!i===signup}
            onClick={() => { setSignup(!!i); setVisible(false); run('', () => {}); }}>{label}</button>)}
        </div>
        <form key={signup} onSubmit={submit}>
          <h2>{signup ? 'Create an account' : 'Welcome back'}</h2>
          <p>{signup ? 'Set up your local workspace.' : 'Log in to your legal workspace.'}</p>
          <label>Username<span className="input"><UserRound/><input required name="username" autoComplete="username" placeholder="Enter username" autoFocus/></span></label>
          <label>Password<span className="input"><KeyRound/>
            <input required name="password" placeholder={signup ? 'At least 8 characters' : 'Enter password'} minLength={signup ? 8 : 1} type={visible ? 'text' : 'password'} autoComplete={signup ? 'new-password' : 'current-password'}/>
            <button type="button" title={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff/> : <Eye/>}</button>
          </span></label>
          {signup && <label>Confirm password<span className="input"><KeyRound/><input required name="confirm" autoComplete="new-password" type={visible ? 'text' : 'password'} placeholder="Repeat password"/></span></label>}
          {error && <p role="alert">{error}</p>}
          <button className="primary wide" disabled={pending}>{pending ? 'Opening…' : signup ? 'Create workspace' : 'Log in'}<ArrowRight/></button>
        </form>
        <small><LockKeyhole/>Stored on this device</small>
      </section>
    </div>
  </div>;
}
