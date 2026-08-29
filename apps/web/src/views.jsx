import React from 'react';
import { ArrowRight, Check, CircleUserRound, FileText, GitBranch, ListChecks, Mic, MicOff, Play, Settings2, Sparkles, Upload, Volume2 } from 'lucide-react';

export function Login({ email, setEmail, password, setPassword, onSubmit }) { return <main className="login-shell"><header className="app-header login-header"><div className="brand"><span className="brand-mark"><Sparkles size={15} /></span><span>VIVA / FIELD NOTES</span></div><span>VIVA REVIEWER 0.1</span></header><section className="login-grid"><div className="login-copy"><p className="eyebrow">EVIDENCE-LED EXAMINATION</p><h1>Know the work.<br /><em>Ask better.</em></h1><p className="intro-copy">An examiner that studies the project first, then listens for genuine understanding.</p><div className="login-signal"><span>PRIVATE SESSION</span><strong>READY</strong><small>Local development workspace</small></div></div><form className="login-card" onSubmit={onSubmit}><div className="panel-title"><span>SIGN IN TO CONTINUE</span><CircleUserRound size={17} /></div><label>Email address<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" required /></label><label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" required /></label><div className="login-options"><label><input type="checkbox" defaultChecked /> Remember me</label><button type="button">Forgot password?</button></div><button className="lime-button" type="submit">Sign in <ArrowRight size={16} /></button><div className="login-divider">or continue with</div><button className="github-login" type="button" onClick={onSubmit}><GitBranch size={16} /> GitHub</button><p className="signup-copy">Don't have an account? <button type="button">Sign up</button></p></form></section></main>; }
export function Sources({ name, setName, github, setGithub, files, setFiles, domain, setDomain, domainPresets, busy, prepare }) { return <div className="split-layout"><aside className="rail"><div className="rail-title">PROJECT DETAILS</div><label>Project name<input value={name} onChange={(event) => setName(event.target.value)} /></label><label>Domain / discipline<select value={domain} onChange={(event) => setDomain(event.target.value)} style={{ width: '100%', marginTop: '0.4rem', padding: '0.5rem', background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text)', borderRadius: '6px' }}>{Object.entries(domainPresets).map(([key, { label }]) => <option key={key} value={key}>{label}</option>)}</select></label><div className="detail-row"><span>Source mode</span><strong>{github ? 'GitHub repository' : files.length > 0 ? 'Local files' : 'Choose below'}</strong></div><div className="rail-note"><Settings2 size={15} /> Sources stay private to this viva.</div></aside><div className="panel source-panel"><div className="panel-title">UPLOAD YOUR SOURCES <span className="muted">{files.length} local files</span></div><label className="source-url"><GitBranch size={16} /><input value={github} onChange={(event) => setGithub(event.target.value)} placeholder="GitHub URL (optional for non-CS projects)" />{github && <button type="button" style={{ marginLeft: '0.5rem', fontSize: '0.75rem', opacity: 0.6, background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text)' }} onClick={() => setGithub('')}>✕ clear</button>}</label><div className="dropzone"><Upload size={27} /><strong>Drag & drop files here</strong><span>or click to browse — PDF, PPTX, DOCX, TXT, MD</span><small>Works for any branch: reports, theses, design docs, code</small><input type="file" multiple accept=".pdf,.pptx,.docx,.txt,.md" onChange={(event) => setFiles([...event.target.files])} /></div><div className="file-list">{files.map((file) => <div key={file.name}><FileText size={16} /><span>{file.name}</span><Check size={15} /></div>)}{github && <div><GitBranch size={16} /><span>Repository link attached</span><Check size={15} /></div>}</div><button className="lime-button" disabled={busy || (!github && files.length === 0)} onClick={prepare}><Sparkles size={16} /> Prepare knowledge</button></div></div>; }
export function Preparation({ sections, context, domain, busy, start }) { return <div className="prep-grid"><div className="panel status-panel"><div className="panel-title">PREPARATION STATUS</div>{['Parsing documents', 'Extracting concepts', 'Mapping claims', 'Building knowledge graph', 'Generating interview plan'].map((item, index) => <div className="status-item" key={item}><span className="status-check">{index < 4 ? <Check size={13} /> : <Sparkles size={13} />}</span><div><strong>{item}</strong><small>{index < 4 ? 'Completed' : 'In progress...'}</small></div></div>)}</div><div className="panel plan-panel"><div className="panel-title">INTERVIEW PLAN <span className="muted">{domain}</span></div><div className="plan-metrics"><div><span>Duration</span><strong>20 mins</strong></div><div><span>Difficulty</span><strong>Adaptive</strong></div><div><span>Sections</span><strong>{sections.length}</strong></div></div><div className="knowledge-box"><span>KNOWLEDGE SUMMARY</span><p>{context.slice(0, 600)}...</p></div><button className="lime-button" disabled={busy} onClick={start}>Start viva <ArrowRight size={16} /></button></div></div>; }
export function Viva({ question, audio, recording, busy, record, nextQuestion, finish }) {
  const TOTAL = 20 * 60;
  const [secs, setSecs] = React.useState(TOTAL);
  const finishedRef = React.useRef(false);

  React.useEffect(() => {
    const t = setInterval(() => {
      setSecs((s) => {
        const next = Math.max(0, s - 1);
        // Auto-finish 2s after hitting 00:00 so the user sees it
        if (next === 0 && !finishedRef.current && !busy) {
          finishedRef.current = true;
          setTimeout(finish, 2000);
        }
        return next;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [finish, busy]);

  const mm = String(Math.floor(secs / 60)).padStart(2, '0');
  const ss = String(secs % 60).padStart(2, '0');
  const pct = (secs / TOTAL) * 100;
  const timerColor = secs < 60 ? '#f47a64' : secs < 300 ? 'var(--warm)' : 'var(--ink)';
  const timeLabel = secs === 0 ? 'TIME\'S UP — submitting...' : 'TIME REMAINING';

  return <div className="viva-layout"><aside className="viva-rail"><span>SESSION</span><strong>LIVE VIVA</strong><small>Adaptive interviewer</small><div className="time-block"><span>{timeLabel}</span><strong style={{ color: timerColor, transition: 'color 1s' }}>{mm}:{ss}</strong><div className="meter"><i style={{ width: `${pct}%`, transition: 'width 1s linear', background: secs < 60 ? '#f47a64' : secs < 300 ? 'var(--warm)' : 'var(--accent)' }} /></div></div><div className="focus-block"><span>CURRENT FOCUS</span><strong>Project understanding</strong><small>Questions adapt to each answer.</small></div></aside><div className="panel question-panel"><div className="panel-title">AI EXAMINER <span className="muted">LIVE</span></div><div className="question-content"><div className="examiner-avatar"><CircleUserRound size={44} /></div><div className="question-text-area"><span className="question-label">AI EXAMINER</span><p className="question-text">{question || 'Let us begin with the project itself. What did you build, and what part of it did you personally work on?'}</p></div></div>{audio && <button className="audio-button" onClick={() => document.getElementById('viva-audio').play()}><Volume2 size={17} /> Play question</button>}<audio id="viva-audio" src={audio} /><div className="viva-controls"><button className={`record-button ${recording ? 'recording' : ''}`} disabled={busy || secs === 0} onClick={record}>{recording ? <MicOff size={21} /> : <Mic size={21} />}<span>{recording ? 'Stop and send answer' : 'Answer by voice'}</span></button><button className="round-button" disabled={busy || secs === 0} onClick={nextQuestion}><Play size={17} /></button></div><button className="quiet-button" disabled={busy || !question} onClick={finish}>End session and evaluate <ListChecks size={15} /></button></div></div>;
}

export function Transcript({ turns }) { return <div className="panel transcript-panel"><div className="panel-title">TRANSCRIPT <span className="muted">{turns.length} TURNS / EXPORT</span></div><div className="transcript-body">{turns.map((turn, index) => <article className={`transcript-turn ${turn.role}`} key={`${turn.role}-${index}`}><span>{turn.role === 'candidate' ? 'YOU' : 'AI EXAMINER'}</span><p>{turn.content}</p><small>TURN 0{index + 1}</small></article>)}</div></div>; }
export function Evaluation({ evaluation, turns }) {
  // Real data from API when available, else placeholders
  const score = evaluation?.overall_score ?? 8.2;
  const summary = evaluation?.summary ?? 'Strong candidate';
  const reasoning = evaluation?.reasoning ?? '';
  const isCapped = reasoning && reasoning.includes('capped at');
  const competencies = evaluation?.competencies ?? [
    { name: 'Project Understanding', score: 8.9, confidence: 'HIGH' },
    { name: 'Technical Depth',       score: 7.3, confidence: 'MEDIUM' },
    { name: 'Problem Solving',       score: 6.5, confidence: 'MEDIUM' },
    { name: 'Project Ownership',     score: 8.0, confidence: 'HIGH' },
    { name: 'Communication',         score: 7.0, confidence: 'MEDIUM' },
  ];
  const strengths  = evaluation?.strengths  ?? [];
  const weaknesses = evaluation?.weaknesses ?? [];

  return <div className="evaluation-grid">
    <div className="score-card">
      <span>OVERALL SCORE</span>
      <strong>{score.toFixed(1)}<small>/ 10</small></strong>
      <p>{summary}</p>
      {isCapped && <p style={{ color: 'var(--warm)', fontSize: '10px', marginTop: '6px', lineHeight: 1.4 }}>⚠ Coverage cap applied — too few questions answered for full marks.</p>}
      <div className="score-meter"><i style={{ width: `${score * 10}%`, background: score < 5 ? '#f47a64' : score < 7 ? 'var(--warm)' : 'linear-gradient(90deg,var(--warm),var(--accent))' }} /></div>
    </div>
    <div className="panel breakdown">
      <div className="panel-title">SCORE BREAKDOWN</div>
      {competencies.map(({ name, score: s, confidence }) => <div className="score-row" key={name}>
        <span style={{ opacity: confidence === 'LOW' ? 0.5 : 1 }}>{name}</span>
        <i><b style={{ width: `${s * 10}%`, background: confidence === 'LOW' ? '#455e4c' : s < 5 ? '#f47a64' : 'var(--accent)' }} /></i>
        <strong style={{ opacity: confidence === 'LOW' ? 0.5 : 1 }}>{s.toFixed(1)}</strong>
      </div>)}
    </div>
    <div className="panel evidence-card">
      <div className="panel-title">EVIDENCE HIGHLIGHTS</div>
      {strengths.length > 0
        ? strengths.map((s, i) => <p key={i}><Check size={15} /> {s} <b>Strength</b></p>)
        : <p><Check size={15} /> Evaluation results will appear here. <b>—</b></p>}
      {weaknesses.length > 0
        ? weaknesses.map((w, i) => <p key={i}><ListChecks size={15} /> {w} <b>Gap</b></p>)
        : null}
      {reasoning && <pre style={{ marginTop: '10px' }}>{reasoning}</pre>}
      {!evaluation && <pre>{turns.length} transcript turns reviewed.</pre>}
    </div>
  </div>;
}
