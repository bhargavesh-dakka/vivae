import React, { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, CircleUserRound, Sparkles } from 'lucide-react';
import { createRoot } from 'react-dom/client';
import { Login, Preparation, Sources, Transcript, Viva } from './views.jsx';
import { EvaluationView } from './evaluation-view.jsx';
import './styles.css';
import './viewport.css';
import './fit.css';
import './design.css';
import './scale.css';
import './viva-fix.css';

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';
const STEPS = ['Sources', 'Preparation', 'Live viva', 'Transcript', 'Evaluation'];
const Evaluation = EvaluationView;

// Domain presets — each defines a rubric appropriate for that field
const DOMAIN_PRESETS = {
  software: {
    label: 'Software / CS',
    rubric: {
      dimensions: [
        { name: 'Project Understanding', description: 'Demonstrates knowledge of the project goals, requirements, and outcomes.', weight: 1.0 },
        { name: 'Technical Depth', description: 'Understands technical choices, trade-offs, and implementation details.', weight: 1.0 },
        { name: 'Problem Solving', description: 'Can reason about problems encountered and solutions devised.', weight: 1.0 },
        { name: 'Project Ownership', description: 'Shows genuine involvement and personal contribution to the work.', weight: 1.5 },
        { name: 'Communication', description: 'Explains ideas clearly and responds directly to questions.', weight: 0.5 },
      ],
    },
  },
  engineering: {
    label: 'Engineering (Mech / Civil / Elec)',
    rubric: {
      dimensions: [
        { name: 'Problem Definition', description: 'Clearly understands and articulates the engineering problem being solved.', weight: 1.0 },
        { name: 'Methodology', description: 'Explains design or research methodology and rationale for choices.', weight: 1.5 },
        { name: 'Technical Knowledge', description: 'Demonstrates domain-specific engineering knowledge and standards.', weight: 1.0 },
        { name: 'Results & Analysis', description: 'Can interpret results, measurements, and data critically.', weight: 1.0 },
        { name: 'Communication', description: 'Presents findings clearly with appropriate terminology.', weight: 0.5 },
      ],
    },
  },
  science: {
    label: 'Science / Research',
    rubric: {
      dimensions: [
        { name: 'Research Question', description: 'Articulates the research question and its significance.', weight: 1.0 },
        { name: 'Methodology', description: 'Explains experimental or analytical approach and why it was chosen.', weight: 1.5 },
        { name: 'Data & Analysis', description: 'Understands the data collected and can interpret findings.', weight: 1.0 },
        { name: 'Scientific Depth', description: 'Shows depth of domain knowledge and awareness of literature.', weight: 1.0 },
        { name: 'Communication', description: 'Communicates findings precisely and responds well to challenges.', weight: 0.5 },
      ],
    },
  },
  business: {
    label: 'Business / Management',
    rubric: {
      dimensions: [
        { name: 'Problem Understanding', description: 'Understands the business problem or opportunity addressed.', weight: 1.0 },
        { name: 'Strategic Thinking', description: 'Demonstrates ability to reason about strategy, trade-offs, and stakeholders.', weight: 1.5 },
        { name: 'Domain Knowledge', description: 'Shows command of relevant business, financial, or market concepts.', weight: 1.0 },
        { name: 'Personal Contribution', description: 'Clearly articulates their own role and decisions in the project.', weight: 1.0 },
        { name: 'Communication', description: 'Presents ideas coherently and handles challenge well.', weight: 0.5 },
      ],
    },
  },
};

function App() {
  const [signedIn, setSignedIn] = useState(false);
  const [authError, setAuthError] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [page, setPage] = useState(0);
  const [name, setName] = useState('Sugar Monitoring App');
  const [github, setGithub] = useState('https://github.com/bhargavesh-dakka/Sugar-Monitoring-App');
  const [files, setFiles] = useState([]);
  const [domain, setDomain] = useState('software');
  const [context, setContext] = useState('');
  const [sections, setSections] = useState([]);
  const [interviewId, setInterviewId] = useState('');
  const [turns, setTurns] = useState([]);
  const [question, setQuestion] = useState('');
  const [audio, setAudio] = useState('');
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('Ready when you are.');
  const [evaluation, setEvaluation] = useState(null);
  const recorder = useRef(null);
  const chunks = useRef([]);

  // ── Timer lives here so it survives page navigation ──────────────────────
  const TOTAL_SECS = 20 * 60;
  const [secs, setSecs] = useState(TOTAL_SECS);
  const finishedRef = useRef(false);

  useEffect(() => {
    // Only tick when the user is on the viva page AND the model is not busy
    if (page !== 2 || busy) return;
    const t = setInterval(() => {
      setSecs((s) => {
        const next = Math.max(0, s - 1);
        if (next === 0 && !finishedRef.current) {
          finishedRef.current = true;
          setTimeout(finish, 2000);
        }
        return next;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [page, busy]); // re-evaluate whenever page or busy changes

  const request = async (path, options = {}) => { const headers = new Headers(options.headers || {}); const token = localStorage.getItem('viva_access_token'); if (token) headers.set('Authorization', `Bearer ${token}`); const response = await fetch(`${API}${path}`, { ...options, headers }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Request failed'); return data; };
  useEffect(() => { const token = localStorage.getItem('viva_access_token'); if (!token) return; request('/auth/me').then(() => setSignedIn(true)).catch(() => localStorage.removeItem('viva_access_token')); }, []);
  async function signIn(event) { event?.preventDefault(); setAuthError(''); try { const data = await request('/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) }); localStorage.setItem('viva_access_token', data.access_token); setSignedIn(true); setStatus('Signed in.'); } catch (error) { setAuthError(error.message); } }
  const clean = (value) => { try { const decision = JSON.parse(value); return decision.question || 'Please describe what you built and the part you personally implemented.'; } catch { return value || 'Please describe what you built and the part you personally implemented.'; } };
  // Extract question from the structured decision field (v0.2) or fall back to parsing raw content
  const extractQuestion = (data) => { if (data?.decision?.question) return data.decision.question; const raw = data?.result?.messages?.at(-1)?.content || ''; return clean(raw); };
  async function prepare() { setBusy(true); setStatus('Parsing project sources...'); try { let markdown = ''; if (github) { const form = new FormData(); form.append('repository_url', github); const doc = await request('/repositories/github', { method: 'POST', body: form }); markdown = await request(`/documents/${doc.id}/markdown`).catch(() => ''); if (!markdown) { const resp = await fetch(`${API}/documents/${doc.id}/markdown`, { headers: { Authorization: `Bearer ${localStorage.getItem('viva_access_token')}` } }); markdown = await resp.text(); } } if (files.length > 0) { const form = new FormData(); files.forEach((file) => form.append('files', file)); const batch = await request('/documents/batch', { method: 'POST', body: form }); const parts = await Promise.all(batch.documents.map(async (doc) => { const resp = await fetch(`${API}/documents/${doc.id}/markdown`, { headers: { Authorization: `Bearer ${localStorage.getItem('viva_access_token')}` } }); return resp.text(); })); markdown = (markdown ? [markdown, ...parts] : parts).join('\n\n'); } if (!markdown.trim()) throw new Error('No content could be extracted. Please check your sources.'); const data = await request('/knowledge/context', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project_name: name, markdown }) }); setContext(data.model_context); setSections(data.sections || []); setPage(1); setStatus('Knowledge ready.'); } catch (error) { setStatus(error.message); } finally { setBusy(false); } }
  async function start() { setBusy(true); setStatus('Opening viva room...'); try { const rubric = DOMAIN_PRESETS[domain]?.rubric; const data = await request('/interviews', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project_name: name, model_context: context, ...(rubric ? { rubric } : {}) }) }); setInterviewId(data.id); setTurns([]); setSecs(TOTAL_SECS); finishedRef.current = false; setPage(2); await nextQuestion(data.id); } catch (error) { setStatus(error.message); } finally { setBusy(false); } }
  async function nextQuestion(id = interviewId) { setBusy(true); setStatus('Examiner is thinking...'); try { const data = await request(`/interviews/${id}/next`, { method: 'POST' }); const text = extractQuestion(data); setQuestion(text); setTurns((items) => [...items, { role: 'interviewer', content: text }]); setStatus(`Connected through ${data.provider}.`); } catch (error) { setStatus(error.message); } finally { setBusy(false); } }
  async function sendVoice(blob) { setBusy(true); setStatus('Transcribing your answer...'); try { const form = new FormData(); form.append('audio', blob, 'answer.webm'); const data = await request(`/interviews/${interviewId}/voice-turn`, { method: 'POST', body: form }); setTurns((items) => [...items, { role: 'candidate', content: data.transcript }, { role: 'interviewer', content: data.question }]); setQuestion(data.question); setAudio(`data:${data.audio_content_type};base64,${data.audio_base64}`); setStatus('Follow-up ready.'); } catch (error) { setStatus(error.message); } finally { setBusy(false); } }
  async function record() { if (recording) { recorder.current.stop(); setRecording(false); return; } if (!navigator.mediaDevices) return setStatus('Microphone access is unavailable.'); const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); const instance = new MediaRecorder(stream); chunks.current = []; instance.ondataavailable = (event) => chunks.current.push(event.data); instance.onstop = () => { stream.getTracks().forEach((track) => track.stop()); sendVoice(new Blob(chunks.current, { type: 'audio/webm' })); }; recorder.current = instance; instance.start(); setRecording(true); setStatus('Recording your answer...'); }
  async function finish() { if (!turns.some((turn) => turn.role === 'candidate')) { setStatus('Add a candidate response before evaluating.'); return; } setBusy(true); setStatus('Building evaluation...'); try { setEvaluation(await request(`/interviews/${interviewId}/evaluate`, { method: 'POST' })); setPage(4); setStatus('Evaluation ready.'); } catch (error) { setStatus(error.message); } finally { setBusy(false); } }
  function signOut() { localStorage.removeItem('viva_access_token'); setSignedIn(false); setPage(0); setContext(''); setSections([]); setInterviewId(''); setTurns([]); setQuestion(''); setAudio(''); setEvaluation(null); setSecs(TOTAL_SECS); finishedRef.current = false; setStatus('Ready when you are.'); }
  if (!signedIn) return <><Login email={email} setEmail={setEmail} password={password} setPassword={setPassword} onSubmit={signIn} /><div className="auth-error">{authError}</div></>;
  return <main className="app-shell"><header className="app-header"><div className="brand"><span className="brand-mark"><Sparkles size={15} /></span><span>VIVA / FIELD NOTES</span></div><nav className="step-nav">{STEPS.map((label, index) => <button key={label} className={page === index ? 'active' : ''} disabled={(index === 1 && !context) || (index === 2 && !interviewId) || (index === 3 && !turns.length) || (index === 4 && !evaluation)} onClick={() => setPage(index)}><span>0{index + 1}</span>{label}</button>)}</nav><div className="header-user"><span className="online-dot" />{status}<button id="logout-btn" title="Sign out" onClick={signOut} style={{ background: 'none', border: '1px solid var(--line)', color: 'var(--muted)', padding: '4px 10px', fontSize: '9px', fontFamily: "'DM Mono',monospace", letterSpacing: '.08em', cursor: 'pointer', borderRadius: '3px' }}>SIGN OUT</button><CircleUserRound size={22} /></div></header><section className="page-intro"><div><p className="eyebrow">PROJECT VIVA / 2026</p><h1>{['Bring the work.', 'Make it legible.', 'Defend the work.', 'Read the record.', 'See the evidence.'][page]}</h1><p className="intro-copy">{['Upload the project, report, or repository. The examiner will study it before asking a single question.', 'Your project has been mapped into a working knowledge base for the examiner.', 'A focused, adaptive examination based on what you actually built.', 'Every question and answer, preserved for a human-readable review.', 'A grounded assessment of understanding, ownership, and technical depth.'][page]}</p></div><div className="page-counter"><span>PAGE</span><strong>0{page + 1}</strong><small>/ 05</small></div></section><section className="content-frame">{page === 0 && <Sources {...{ name, setName, github, setGithub, files, setFiles, domain, setDomain, domainPresets: DOMAIN_PRESETS, busy, prepare }} />}{page === 1 && <Preparation sections={sections} context={context} busy={busy} start={start} domain={domain} domainLabel={DOMAIN_PRESETS[domain]?.label} />}{page === 2 && <Viva {...{ question, audio, recording, busy, record, nextQuestion, finish, secs, totalSecs: TOTAL_SECS }} />}{page === 3 && <Transcript turns={turns} />}{page === 4 && <Evaluation evaluation={evaluation} turns={turns} />}</section><footer className="app-footer"><span>LOCAL API / {API.replace('http://', '')}</span><div><button onClick={() => page && setPage(page - 1)} disabled={!page}><ArrowLeft size={15} /> Back</button><button onClick={() => page < 4 && setPage(page + 1)} disabled={(page === 0 && !context) || (page === 1 && !interviewId) || (page === 2 && !turns.length) || (page === 3 && !evaluation)}>Continue <ArrowRight size={15} /></button></div><span>VIVA REVIEWER 0.2</span></footer></main>;
}

createRoot(document.getElementById('root')).render(<App />);
