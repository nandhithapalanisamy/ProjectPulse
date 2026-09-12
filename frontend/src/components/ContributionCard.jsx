import React from 'react';
import { Users, AlertTriangle, ShieldCheck, GitCommit, CheckSquare, FileText, Award, Info } from 'lucide-react';

export const ContributionCard = ({ analysis }) => {
  if (!analysis) {
    return (
      <div className="card" style={{ padding: '24px', textAlign: 'center' }}>
        <p style={{ color: 'var(--text-soft)' }}>Loading student contribution analytics...</p>
      </div>
    );
  }

  const { students = [], is_uneven_warning, warning_message, disclaimer } = analysis;

  const getIndicatorBadge = (indicator) => {
    if (indicator === 'HIGH') {
      return (
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '4px 10px', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 700, backgroundColor: '#ecfdf5', color: '#065f46', border: '1px solid #a7f3d0' }}>
          <ShieldCheck size={12} /> HIGH CONTRIBUTION
        </span>
      );
    }
    if (indicator === 'MODERATE') {
      return (
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '4px 10px', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 700, backgroundColor: '#eff6ff', color: '#1e40af', border: '1px solid #bfdbfe' }}>
          MODERATE CONTRIBUTION
        </span>
      );
    }
    return (
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '4px 10px', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 700, backgroundColor: '#fffbeb', color: '#92400e', border: '1px solid #fde68a' }}>
        <AlertTriangle size={12} /> ATTENTION RECOMMENDED
      </span>
    );
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Users size={20} color="#2563eb" />
            Student Contribution Multi-Signal Analysis
          </h3>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)', marginTop: '2px' }}>
            Assistive synthesis across tasks, git commits, document deliverables, and panel reviews.
          </p>
        </div>
      </div>

      {/* Uneven Contribution Warning Banner */}
      {is_uneven_warning && (
        <div style={{ padding: '14px 18px', backgroundColor: '#fffbeb', border: '1px solid #fde68a', borderRadius: 'var(--radius-md)', marginBottom: '20px', display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
          <AlertTriangle size={20} color="#d97706" style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <h4 style={{ fontSize: '0.88rem', fontWeight: 700, color: '#92400e' }}>
              Workload Imbalance Indicator
            </h4>
            <p style={{ fontSize: '0.84rem', color: '#b45309', marginTop: '2px' }}>
              {warning_message}
            </p>
          </div>
        </div>
      )}

      {/* Student Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px', marginBottom: '20px' }}>
        {students.map((student) => {
          const ev = student.evidence || {};
          return (
            <div key={student.student_id} style={{ border: '1px solid var(--border-light)', borderRadius: 'var(--radius-lg)', padding: '18px', backgroundColor: '#ffffff', boxShadow: 'var(--shadow-sm)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                <div>
                  <h4 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-main)' }}>
                    {student.student_name}
                  </h4>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', display: 'flex', gap: '8px', marginTop: '2px' }}>
                    <span>{student.roll_number || 'ID: ' + student.student_id.slice(-6)}</span>
                    <span>•</span>
                    <span style={{ fontWeight: 600, color: '#2563eb' }}>{student.role}</span>
                  </div>
                </div>
                {getIndicatorBadge(student.indicator)}
              </div>

              {/* Assistive Note */}
              <div style={{ padding: '8px 12px', backgroundColor: '#f8fafc', borderRadius: 'var(--radius-sm)', borderLeft: '3px solid #3b82f6', marginBottom: '14px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                {student.assistive_note}
              </div>

              {/* Signals Metric Badges */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px', marginBottom: '14px' }}>
                <div style={{ padding: '8px 10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-sm)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <CheckSquare size={16} color="#10b981" />
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Tasks</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>{ev.tasks_completed}/{ev.tasks_assigned}</div>
                  </div>
                </div>

                <div style={{ padding: '8px 10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-sm)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <GitCommit size={16} color="#2563eb" />
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Commits</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>{ev.github_commits}</div>
                  </div>
                </div>

                <div style={{ padding: '8px 10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-sm)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <FileText size={16} color="#8b5cf6" />
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Submissions</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>{ev.submissions_made}</div>
                  </div>
                </div>

                <div style={{ padding: '8px 10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-sm)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Award size={16} color="#f59e0b" />
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Avg Review</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>{ev.review_score?.toFixed(0)}/100</div>
                  </div>
                </div>
              </div>

              {/* Evidence Bullet Points */}
              <div style={{ borderTop: '1px solid var(--border-light)', paddingTop: '10px' }}>
                <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-soft)', textTransform: 'uppercase' }}>Evidence Signals:</span>
                <ul style={{ listStyle: 'none', paddingLeft: 0, marginTop: '6px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  {(ev.summary_points || []).map((pt, pIdx) => (
                    <li key={pIdx} style={{ fontSize: '0.78rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
                      <span style={{ color: '#2563eb' }}>›</span>
                      <span>{pt}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          );
        })}
      </div>

      {/* Ethical AI Principle Disclaimer */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 14px', backgroundColor: '#f1f5f9', borderRadius: 'var(--radius-md)', fontSize: '0.78rem', color: 'var(--text-soft)' }}>
        <Info size={16} color="#64748b" style={{ flexShrink: 0 }} />
        <span>{disclaimer}</span>
      </div>
    </div>
  );
};
