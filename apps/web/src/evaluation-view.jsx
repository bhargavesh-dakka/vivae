import React from 'react';
import { Check, ListChecks } from 'lucide-react';

/**
 * Extract the EvaluationResult from the API response.
 * v0.2 API returns evaluation.evaluation as a structured object.
 * Falls back to parsing evaluation.raw_result for backward compatibility.
 */
function reportData(evaluation) {
  // v0.2 structured path
  if (evaluation?.evaluation) return evaluation.evaluation;
  // legacy fallback: parse raw messages content
  const content = evaluation?.result?.messages?.at(-1)?.content;
  if (!content) return {};
  try { return JSON.parse(content); } catch { return {}; }
}

function confidenceWidth(confidence) {
  if (confidence === 'HIGH') return '100%';
  if (confidence === 'MEDIUM') return '60%';
  return '25%';
}

export function EvaluationView({ evaluation, turns }) {
  const report = reportData(evaluation);
  const score = typeof report.overall_score === 'number' ? report.overall_score
    : typeof report.score === 'number' ? report.score
    : null;
  const competencies = report.competencies || [];

  return (
    <div className="evaluation-grid">
      {/* Overall score card */}
      <div className="score-card">
        <span>OVERALL SCORE</span>
        <strong>
          {score === null ? '—' : score.toFixed(1)}
          <small>{score === null ? '' : '/ 10'}</small>
        </strong>
        <p>{score === null ? 'No valid score returned' : (report.summary || 'Evidence-backed result')}</p>
        <div className="score-meter">
          <i style={{ width: score === null ? '0%' : `${score * 10}%` }} />
        </div>
      </div>

      {/* Per-competency breakdown */}
      <div className="panel breakdown">
        <div className="panel-title">SCORE BREAKDOWN</div>
        {competencies.length > 0
          ? competencies.map((c) => (
              <div className="score-row" key={c.name}>
                <span>{c.name}</span>
                <i><b style={{ width: `${(c.score / 10) * 100}%` }} /></i>
                <strong>{typeof c.score === 'number' ? c.score.toFixed(1) : '—'}</strong>
              </div>
            ))
          : (
            <div className="knowledge-box">
              <span>{(report.competency || 'OVERALL ASSESSMENT').toUpperCase()}</span>
              <p>{report.reasoning || 'The evaluator did not return a structured breakdown.'}</p>
              <div className="score-row">
                <span>Confidence</span>
                <i><b style={{ width: confidenceWidth(report.confidence) }} /></i>
                <strong>{report.confidence || 'N/A'}</strong>
              </div>
            </div>
          )
        }
      </div>

      {/* Evidence highlights */}
      <div className="panel evidence-card">
        <div className="panel-title">EVIDENCE HIGHLIGHTS</div>

        {/* Competency-level evidence when available */}
        {competencies.length > 0 && competencies.map((c) => (
          <div key={c.name}>
            {(c.supporting_evidence || []).map((item) => (
              <p key={item}><Check size={15} /> <b>{c.name}:</b> {item}</p>
            ))}
            {(c.weaknesses || []).map((item) => (
              <p key={item}><ListChecks size={15} /> <b>{c.name}:</b> {item}</p>
            ))}
          </div>
        ))}

        {/* Top-level strengths / weaknesses */}
        {(report.strengths || []).map((item) => (
          <p key={item}><Check size={15} /> {item}</p>
        ))}
        {(report.weaknesses || []).map((item) => (
          <p key={item}><ListChecks size={15} /> {item}</p>
        ))}

        {/* Fallback for legacy single-competency format */}
        {competencies.length === 0 && !report.strengths?.length && !report.weaknesses?.length && (
          <>
            {(report.supporting_evidence || []).map((item) => (
              <p key={item}><Check size={15} /> {item}</p>
            ))}
            {!report.supporting_evidence?.length && (
              <p><ListChecks size={15} /> No evidence was returned.</p>
            )}
          </>
        )}

        {report.reasoning && (
          <div className="knowledge-box" style={{ marginTop: '1rem' }}>
            <span>REASONING</span>
            <p>{report.reasoning}</p>
          </div>
        )}

        <pre>{evaluation ? JSON.stringify(report, null, 2) : `${turns.length} transcript turns reviewed.`}</pre>
      </div>
    </div>
  );
}
