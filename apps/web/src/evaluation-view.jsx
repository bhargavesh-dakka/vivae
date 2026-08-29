import React, { useState } from 'react';
import { Check, ChevronDown, ChevronUp, AlertTriangle, TrendingUp, TrendingDown, Award } from 'lucide-react';

function reportData(evaluation) {
  if (evaluation?.evaluation) return evaluation.evaluation;
  const content = evaluation?.result?.messages?.at(-1)?.content;
  if (!content) return {};
  try { return JSON.parse(content); } catch { return {}; }
}

function scoreColor(s) {
  if (s >= 7.5) return 'var(--accent)';
  if (s >= 5)   return 'var(--warm)';
  return '#f47a64';
}

function confidencePill(c) {
  const colors = { HIGH: 'var(--accent)', MEDIUM: 'var(--warm)', LOW: '#f47a64' };
  return (
    <span style={{
      fontSize: '9px', fontFamily: "'DM Mono',monospace", letterSpacing: '.08em',
      padding: '2px 7px', border: `1px solid ${colors[c] || 'var(--line)'}`,
      color: colors[c] || 'var(--muted)', borderRadius: '2px',
    }}>{c || 'N/A'}</span>
  );
}

function CompetencyCard({ c }) {
  const [open, setOpen] = useState(false);
  const hasDetail = (c.supporting_evidence?.length > 0) || (c.weaknesses?.length > 0);

  return (
    <div style={{
      border: '1px solid var(--line)', marginBottom: '10px',
      background: 'linear-gradient(145deg,#0f1f18,#0a1510)',
    }}>
      {/* Header row */}
      <div
        style={{
          display: 'flex', alignItems: 'center', gap: '12px',
          padding: '14px 16px', cursor: hasDetail ? 'pointer' : 'default',
        }}
        onClick={() => hasDetail && setOpen(o => !o)}
      >
        {/* Score badge */}
        <div style={{
          minWidth: '44px', height: '44px', borderRadius: '4px',
          background: '#162a1e', border: `1px solid ${scoreColor(c.score)}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: scoreColor(c.score), fontWeight: 700, fontSize: '16px',
          fontFamily: "'DM Mono',monospace",
        }}>
          {typeof c.score === 'number' ? c.score.toFixed(1) : '—'}
        </div>

        {/* Name + confidence */}
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600, fontSize: '14px', color: 'var(--ink)' }}>{c.name}</div>
          <div style={{ marginTop: '4px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            {confidencePill(c.confidence)}
            {c.supporting_evidence?.length > 0 && (
              <span style={{ fontSize: '10px', color: 'var(--accent)', fontFamily: "'DM Mono',monospace" }}>
                {c.supporting_evidence.length} evidence
              </span>
            )}
            {c.weaknesses?.length > 0 && (
              <span style={{ fontSize: '10px', color: '#f47a64', fontFamily: "'DM Mono',monospace" }}>
                {c.weaknesses.length} gap{c.weaknesses.length > 1 ? 's' : ''}
              </span>
            )}
          </div>
        </div>

        {/* Bar */}
        <div style={{ width: '120px', height: '4px', background: '#1e3b2b', borderRadius: '2px' }}>
          <div style={{
            height: '100%', borderRadius: '2px', transition: 'width .4s',
            width: `${(c.score / 10) * 100}%`, background: scoreColor(c.score),
          }} />
        </div>

        {hasDetail && (
          <div style={{ color: 'var(--muted)', marginLeft: '4px' }}>
            {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </div>
        )}
      </div>

      {/* Expanded evidence */}
      {open && hasDetail && (
        <div style={{ borderTop: '1px solid var(--line)', padding: '12px 16px', display: 'grid', gap: '8px' }}>
          {c.supporting_evidence?.map((item, i) => (
            <div key={i} style={{ display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
              <TrendingUp size={13} style={{ color: 'var(--accent)', marginTop: '2px', flexShrink: 0 }} />
              <span style={{ fontSize: '13px', color: 'var(--muted)', lineHeight: 1.5 }}>{item}</span>
            </div>
          ))}
          {c.weaknesses?.map((item, i) => (
            <div key={i} style={{ display: 'flex', gap: '10px', alignItems: 'flex-start' }}>
              <TrendingDown size={13} style={{ color: '#f47a64', marginTop: '2px', flexShrink: 0 }} />
              <span style={{ fontSize: '13px', color: 'var(--muted)', lineHeight: 1.5 }}>{item}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function EvaluationView({ evaluation, turns }) {
  const report = reportData(evaluation);
  const score = typeof report.overall_score === 'number' ? report.overall_score : null;
  const competencies = report.competencies || [];
  const strengths = report.strengths || [];
  const weaknesses = report.weaknesses || [];
  const isCapped = report.reasoning?.includes('capped at') || report.reasoning?.includes('cap');

  return (
    <div style={{ maxWidth: '1080px', margin: '0 auto', display: 'grid', gap: '16px' }}>

      {/* ── Top row: score + summary ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr', gap: '16px' }}>

        {/* Score card */}
        <div style={{
          background: 'linear-gradient(145deg,#12271d,#0d1b15)',
          border: '1px solid var(--line)', padding: '24px',
          display: 'flex', flexDirection: 'column', gap: '8px',
        }}>
          <span style={{ font: "10px 'DM Mono',monospace", letterSpacing: '.12em', color: 'var(--muted)' }}>
            OVERALL SCORE
          </span>
          <div style={{
            fontSize: '72px', lineHeight: 1, fontWeight: 700,
            letterSpacing: '-.05em', color: score !== null ? scoreColor(score) : 'var(--muted)',
          }}>
            {score !== null ? score.toFixed(1) : '—'}
            <span style={{ fontSize: '16px', color: 'var(--muted)', fontFamily: "'DM Mono',monospace", fontWeight: 400 }}>
              {score !== null ? ' /10' : ''}
            </span>
          </div>
          <div style={{ height: '4px', background: '#1e3b2b', borderRadius: '2px', marginTop: '4px' }}>
            <div style={{
              height: '100%', borderRadius: '2px',
              width: score !== null ? `${score * 10}%` : '0%',
              background: score !== null ? scoreColor(score) : 'var(--muted)',
              transition: 'width .6s',
            }} />
          </div>
          {isCapped && (
            <div style={{ display: 'flex', gap: '6px', alignItems: 'flex-start', marginTop: '6px' }}>
              <AlertTriangle size={12} style={{ color: 'var(--warm)', flexShrink: 0, marginTop: '1px' }} />
              <span style={{ fontSize: '10px', color: 'var(--warm)', lineHeight: 1.4 }}>
                Coverage cap applied — too few questions for full marks.
              </span>
            </div>
          )}
        </div>

        {/* Summary + strengths/weaknesses */}
        <div style={{
          background: 'linear-gradient(145deg,#12271d,#0d1b15)',
          border: '1px solid var(--line)', padding: '24px',
          display: 'flex', flexDirection: 'column', gap: '14px',
        }}>
          <div>
            <span style={{ font: "10px 'DM Mono',monospace", letterSpacing: '.12em', color: 'var(--muted)' }}>
              SUMMARY
            </span>
            <p style={{ margin: '8px 0 0', fontSize: '15px', lineHeight: 1.6, color: 'var(--ink)' }}>
              {report.summary || (score === null ? 'No evaluation data returned.' : 'Evidence-backed result.')}
            </p>
          </div>

          {(strengths.length > 0 || weaknesses.length > 0) && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', borderTop: '1px solid var(--line)', paddingTop: '14px' }}>
              {strengths.length > 0 && (
                <div>
                  <span style={{ font: "9px 'DM Mono',monospace", letterSpacing: '.1em', color: 'var(--accent)' }}>
                    STRENGTHS
                  </span>
                  <ul style={{ margin: '8px 0 0', padding: 0, listStyle: 'none', display: 'grid', gap: '6px' }}>
                    {strengths.map((s, i) => (
                      <li key={i} style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
                        <Check size={12} style={{ color: 'var(--accent)', marginTop: '2px', flexShrink: 0 }} />
                        <span style={{ fontSize: '12px', color: 'var(--muted)', lineHeight: 1.5 }}>{s}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {weaknesses.length > 0 && (
                <div>
                  <span style={{ font: "9px 'DM Mono',monospace", letterSpacing: '.1em', color: '#f47a64' }}>
                    GAPS
                  </span>
                  <ul style={{ margin: '8px 0 0', padding: 0, listStyle: 'none', display: 'grid', gap: '6px' }}>
                    {weaknesses.map((w, i) => (
                      <li key={i} style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
                        <AlertTriangle size={12} style={{ color: '#f47a64', marginTop: '2px', flexShrink: 0 }} />
                        <span style={{ fontSize: '12px', color: 'var(--muted)', lineHeight: 1.5 }}>{w}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* ── Bottom row: competencies + reasoning ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '16px' }}>

        {/* Competency breakdown — expandable cards */}
        <div style={{
          background: 'linear-gradient(145deg,#12271d,#0d1b15)',
          border: '1px solid var(--line)', padding: '20px',
        }}>
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            marginBottom: '16px', paddingBottom: '12px', borderBottom: '1px solid var(--line)',
          }}>
            <span style={{ font: "10px 'DM Mono',monospace", letterSpacing: '.12em', color: 'var(--muted)' }}>
              COMPETENCY BREAKDOWN
            </span>
            <span style={{ font: "9px 'DM Mono',monospace", color: 'var(--muted)' }}>
              CLICK TO EXPAND EVIDENCE
            </span>
          </div>
          {competencies.length > 0
            ? competencies.map(c => <CompetencyCard key={c.name} c={c} />)
            : <p style={{ color: 'var(--muted)', fontSize: '13px' }}>No competency data returned.</p>
          }
        </div>

        {/* Reasoning panel */}
        <div style={{
          background: 'linear-gradient(145deg,#12271d,#0d1b15)',
          border: '1px solid var(--line)', padding: '20px',
          display: 'flex', flexDirection: 'column', gap: '14px',
        }}>
          <span style={{ font: "10px 'DM Mono',monospace", letterSpacing: '.12em', color: 'var(--muted)' }}>
            EXAMINER REASONING
          </span>
          {report.reasoning
            ? <p style={{ fontSize: '13px', lineHeight: 1.7, color: 'var(--muted)', margin: 0 }}>{report.reasoning}</p>
            : <p style={{ fontSize: '13px', color: 'var(--muted)', margin: 0 }}>No reasoning provided.</p>
          }

          <div style={{ borderTop: '1px solid var(--line)', paddingTop: '14px', marginTop: 'auto' }}>
            <span style={{ font: "9px 'DM Mono',monospace", letterSpacing: '.1em', color: 'var(--muted)' }}>
              SESSION STATS
            </span>
            <div style={{ marginTop: '10px', display: 'grid', gap: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                <span style={{ color: 'var(--muted)' }}>Transcript turns</span>
                <strong style={{ color: 'var(--ink)', fontFamily: "'DM Mono',monospace" }}>{turns.length}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                <span style={{ color: 'var(--muted)' }}>Competencies assessed</span>
                <strong style={{ color: 'var(--ink)', fontFamily: "'DM Mono',monospace" }}>{competencies.length}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                <span style={{ color: 'var(--muted)' }}>Evidence points</span>
                <strong style={{ color: 'var(--accent)', fontFamily: "'DM Mono',monospace" }}>
                  {competencies.reduce((n, c) => n + (c.supporting_evidence?.length || 0), 0)}
                </strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                <span style={{ color: 'var(--muted)' }}>Gaps identified</span>
                <strong style={{ color: '#f47a64', fontFamily: "'DM Mono',monospace" }}>
                  {competencies.reduce((n, c) => n + (c.weaknesses?.length || 0), 0)}
                </strong>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
