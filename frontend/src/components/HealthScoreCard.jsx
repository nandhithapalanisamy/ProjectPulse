import React from 'react';
import { ShieldCheck, AlertTriangle, AlertCircle, TrendingUp, Info, ArrowRight, CheckCircle2 } from 'lucide-react';
import { StatusBadge } from './StatusBadge';

export const HealthScoreCard = ({ health, onRefresh }) => {
  if (!health) {
    return (
      <div className="card" style={{ padding: '30px', textAlign: 'center' }}>
        <p style={{ color: 'var(--text-soft)' }}>Loading project health analytics...</p>
      </div>
    );
  }

  const score = health.score ?? 75;
  const category = (health.category || 'HEALTHY').toUpperCase().replace(/\s+/g, '_');
  
  let boxClass = 'healthy';
  let categoryLabel = 'HEALTHY';
  let badgeColor = '#10b981';
  let statusIcon = <ShieldCheck size={28} color="#10b981" />;

  if (category === 'NEEDS_ATTENTION') {
    boxClass = 'needs-attention';
    categoryLabel = 'NEEDS ATTENTION';
    badgeColor = '#f59e0b';
    statusIcon = <AlertTriangle size={28} color="#f59e0b" />;
  } else if (category === 'AT_RISK') {
    boxClass = 'at-risk';
    categoryLabel = 'AT RISK';
    badgeColor = '#ef4444';
    statusIcon = <AlertCircle size={28} color="#ef4444" />;
  }

  const factorKeys = [
    { key: 'milestone_completion', label: 'Milestone Progress (25%)' },
    { key: 'task_completion', label: 'Task Execution (15%)' },
    { key: 'submission_timeliness', label: 'Timeliness (15%)' },
    { key: 'review_performance', label: 'Review Marks (15%)' },
    { key: 'github_activity', label: 'GitHub Activity (15%)' },
    { key: 'guide_feedback', label: 'Guide Feedback (10%)' },
    { key: 'activity_trend', label: 'Recent Velocity (5%)' },
  ];

  return (
    <div className="health-score-card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <div>
          <h3 style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--text-main)', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <TrendingUp size={20} color="#2563eb" />
            AI Project Health Score
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>
            Dynamic multi-factor academic lifecycle analysis
          </p>
        </div>
        <StatusBadge status={categoryLabel} type="health" />
      </div>

      {/* Main Score Hero */}
      <div className={`health-gauge-box ${boxClass}`}>
        <div className={`health-num ${boxClass}`}>
          {score}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            {statusIcon}
            <span style={{ fontSize: '1.25rem', fontWeight: 800, color: badgeColor }}>
              {categoryLabel}
            </span>
          </div>
          <p style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
            {category === 'HEALTHY' && "Project deliverables, tasks, and repository velocity are in sync with milestones."}
            {category === 'NEEDS_ATTENTION' && "Moderate progress variance identified. Requires team coordination or milestone sync."}
            {category === 'AT_RISK' && "Critical delays detected across deliverables, inactive repository, or low evaluation."}
          </p>
        </div>
      </div>

      {/* Explainable AI Diagnosis: "Why?" */}
      <div style={{ marginBottom: '20px', padding: '16px 18px', backgroundColor: '#f8fafc', borderRadius: 'var(--radius-lg)', border: '1px solid var(--border-light)' }}>
        <h4 style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Info size={16} color="#475569" />
          Why is this score assigned? (Factor Diagnosis)
        </h4>
        <ul style={{ listStyleType: 'none', paddingLeft: '4px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {(health.reasons_why || []).map((reason, idx) => (
            <li key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', fontSize: '0.84rem', color: 'var(--text-muted)' }}>
              <span style={{ color: badgeColor, fontWeight: 700, marginTop: '2px' }}>•</span>
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Recommended Action */}
      <div style={{ marginBottom: '24px', padding: '16px 18px', backgroundColor: '#eff6ff', borderRadius: 'var(--radius-lg)', border: '1px solid #bfdbfe' }}>
        <h4 style={{ fontSize: '0.88rem', fontWeight: 700, color: '#1e40af', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <ArrowRight size={16} color="#2563eb" />
          Recommended Faculty & Student Action
        </h4>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {(health.recommended_actions || []).map((action, idx) => (
            <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.84rem', color: '#1e3a8a', fontWeight: 500 }}>
              <CheckCircle2 size={14} color="#2563eb" />
              <span>{action}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Factor Breakdown Grid */}
      <div>
        <h4 style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-soft)', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '12px' }}>
          Scoring Component Breakdown
        </h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
          {factorKeys.map(({ key, label }) => {
            const factor = health.factors ? health.factors[key] : null;
            if (!factor) return null;
            const fScore = factor.score ?? 0;
            const fStatus = factor.status;
            let barColor = '#10b981';
            if (fStatus === 'CRITICAL' || fScore < 50) barColor = '#ef4444';
            else if (fStatus === 'NEEDS_IMPROVEMENT' || fScore < 70) barColor = '#f59e0b';

            return (
              <div key={key} style={{ padding: '12px 14px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-light)', backgroundColor: '#ffffff' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-main)' }}>{factor.name}</span>
                  <span style={{ fontSize: '0.85rem', fontWeight: 700, color: barColor }}>{fScore.toFixed(0)}/100</span>
                </div>
                <div className="progress-bar-bg" style={{ height: '6px', marginBottom: '6px' }}>
                  <div className="progress-bar-fill" style={{ width: `${fScore}%`, backgroundColor: barColor, height: '100%' }} />
                </div>
                <p style={{ fontSize: '0.74rem', color: 'var(--text-soft)', lineHeight: 1.3 }}>
                  {factor.detail}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
