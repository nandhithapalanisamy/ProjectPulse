import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { 
  Activity, 
  ShieldAlert, 
  ShieldCheck, 
  AlertTriangle, 
  CheckCircle2, 
  TrendingUp, 
  Sliders, 
  HelpCircle,
  Clock,
  Layers,
  Award,
  GitBranch
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell 
} from 'recharts';
import { useAuth } from '../context/AuthContext';

export const HealthPage = () => {
  const [searchParams] = useSearchParams();
  const urlProjectId = searchParams.get('project_id');

  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [healthData, setHealthData] = useState(null);
  const [currentProject, setCurrentProject] = useState(null);
  const [loading, setLoading] = useState(true);

  const { user, role } = useAuth();

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects/');
      setProjects(res.data);
      if (res.data.length > 0) {
        const targetId = urlProjectId || res.data[0].project_id;
        setSelectedProjectId(targetId);
        loadProjectHealth(targetId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadProjectHealth = async (pId) => {
    try {
      const [hRes, pRes] = await Promise.all([
        api.get(`/health/project/${pId}`),
        api.get(`/projects/${pId}`).catch(() => ({ data: null }))
      ]);
      setHealthData(hRes.data);
      setCurrentProject(pRes.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    loadProjectHealth(pId);
  };

  const healthScore = healthData?.overall_score ?? healthData?.score ?? 0;

  // Prepare factor score chart data dynamically supporting both breakdowns and flat keys
  const factorData = React.useMemo(() => {
    if (!healthData?.factors) return [];
    
    // Check if factors is an object of FactorBreakdown items
    const entries = Object.entries(healthData.factors);
    if (entries.length > 0 && typeof entries[0][1] === 'object' && entries[0][1] !== null) {
      return entries.map(([key, val]) => ({
        key,
        name: val.name || key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()),
        score: typeof val.score === 'number' ? Math.round(val.score * 10) / 10 : 0,
        weight: typeof val.weight === 'number' ? `${Math.round(val.weight * 100)}%` : (val.weight || '15%'),
        weighted_score: val.weighted_score !== undefined ? val.weighted_score : (typeof val.score === 'number' && typeof val.weight === 'number' ? Number((val.score * val.weight).toFixed(1)) : undefined),
        detail: val.detail || ''
      }));
    }

    const getVal = (primary, fallback) => {
      const v = healthData.factors[primary] ?? healthData.factors[fallback] ?? 0;
      return typeof v === 'object' && v !== null ? (v.score ?? 0) : (Number(v) || 0);
    };

    return [
      { key: 'milestones', name: 'Milestones', score: getVal('milestone_completion', 'milestone_score'), weight: '25%', detail: 'Scheduled deliverable completion vs target dates' },
      { key: 'tasks', name: 'Tasks', score: getVal('task_completion', 'task_score'), weight: '15%', detail: 'Individual task completion ratio' },
      { key: 'timeliness', name: 'Timeliness', score: getVal('submission_timeliness', 'timeliness_score'), weight: '15%', detail: 'Absence of late submissions' },
      { key: 'reviews', name: 'Reviews', score: getVal('review_performance', 'review_score'), weight: '15%', detail: 'Average marks scored across conducted reviews' },
      { key: 'github', name: 'GitHub Code', score: getVal('github_activity', 'github_score'), weight: '15%', detail: 'Commit regularity and days since last commit' },
      { key: 'feedback', name: 'Guide Feedback', score: getVal('guide_feedback', 'feedback_score'), weight: '10%', detail: 'Faculty supervisor ratings and sentiment' }
    ];
  }, [healthData]);

  const riskFactors = (healthData?.risk_factors && healthData.risk_factors.length > 0)
    ? healthData.risk_factors
    : (healthData?.reasons_why && healthData.reasons_why.length > 0)
      ? healthData.reasons_why
      : [];

  const recommendations = (healthData?.recommendations && healthData.recommendations.length > 0)
    ? healthData.recommendations
    : (healthData?.recommended_actions && healthData.recommended_actions.length > 0)
      ? healthData.recommended_actions
      : [];

  const getScoreColor = (score) => {
    if (score >= 75) return '#10b981';
    if (score >= 50) return '#f59e0b';
    return '#ef4444';
  };

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Project Health & Risk Analysis</h1>
          <p className="page-subtitle">
            Continuous algorithmic risk assessment based on milestone pacing, task velocities, code activity, and review scores.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)' }}>Select Project:</span>
          <select 
            className="form-select" 
            style={{ width: 'auto', fontWeight: 600 }}
            value={selectedProjectId}
            onChange={handleProjectSelect}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.project_id}>{p.project_id} - {p.title.slice(0, 32)}...</option>
            ))}
          </select>
        </div>
      </div>

      {/* Distinction Alert: Official Status vs Calculated AI Risk */}
      <div style={{ 
        padding: '14px 18px', 
        backgroundColor: '#eff6ff', 
        border: '1px solid #bfdbfe', 
        borderRadius: '8px', 
        marginBottom: '22px', 
        display: 'flex', 
        alignItems: 'center', 
        gap: '12px' 
      }}>
        <HelpCircle size={20} color="#2563eb" style={{ flexShrink: 0 }} />
        <div style={{ fontSize: '0.85rem', color: '#1e40af', lineHeight: 1.5 }}>
          <strong>Academic Governance Note:</strong> The <em>Official Project Status</em> (e.g. <strong>{currentProject?.status || 'In Progress'}</strong>) is determined strictly by department approvals and defense reviews. The <em>AI Project Health Score</em> is a distinct algorithmic progress advisory signal designed to highlight emerging delivery risks before review deadlines.
        </div>
      </div>

      {/* Top Health Indicators */}
      <div className="kpi-grid" style={{ marginBottom: '24px' }}>
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Overall Health Score</span>
            <Activity size={18} color="#2563eb" />
          </div>
          <div className="kpi-value" style={{ color: getScoreColor(healthScore) }}>
            {healthScore} <span style={{ fontSize: '1rem', color: 'var(--text-soft)' }}>/ 100</span>
          </div>
          <div className="kpi-footer">Composite weighted formula</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Calculated AI Risk Level</span>
            <ShieldAlert size={18} color={healthData?.category === 'HEALTHY' ? '#10b981' : healthData?.category === 'NEEDS ATTENTION' ? '#f59e0b' : '#ef4444'} />
          </div>
          <div className="kpi-value" style={{ fontSize: '1.4rem' }}>
            <span className={`badge ${
              healthData?.category === 'HEALTHY' ? 'badge-healthy' :
              healthData?.category === 'NEEDS ATTENTION' ? 'badge-attention' : 'badge-risk'
            }`} style={{ padding: '6px 14px', fontSize: '0.9rem' }}>
              {healthData?.category || 'HEALTHY'}
            </span>
          </div>
          <div className="kpi-footer">
            {healthData?.category === 'HEALTHY' ? 'Project pacing on schedule' : 'Intervention recommended'}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Official Academic Status</span>
            <Award size={18} color="#8b5cf6" />
          </div>
          <div className="kpi-value" style={{ fontSize: '1.35rem', color: 'var(--text-main)' }}>
            {currentProject?.status || 'In Progress'}
          </div>
          <div className="kpi-footer">Stage: {currentProject?.current_stage || 'Review 0'}</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Supervising Faculty Guide</span>
            <ShieldCheck size={18} color="#10b981" />
          </div>
          <div className="kpi-value" style={{ fontSize: '1.1rem', fontWeight: 700 }}>
            {currentProject?.guide_name || 'Assigned Guide'}
          </div>
          <div className="kpi-footer">{currentProject?.department || 'Computer Science'}</div>
        </div>
      </div>

      {/* Main Factor Scores Chart */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px', marginBottom: '24px' }}>
        <div className="card" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>
              Algorithmic Factor Breakdown (Scores out of 100)
            </h3>
          </div>

          <div style={{ width: '100%', height: 260 }}>
            {factorData.length > 0 ? (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={factorData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} tickLine={false} />
                  <Tooltip 
                    formatter={(val) => [`${val} / 100`, 'Factor Score']}
                    contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} 
                  />
                  <Bar dataKey="score" radius={[4, 4, 0, 0]}>
                    {factorData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={getScoreColor(entry.score)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#94a3b8', fontSize: '0.85rem' }}>
                No factor metrics available
              </div>
            )}
          </div>
        </div>

        {/* Explainable AI Signals & Recommendations */}
        <div className="card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '8px' }}>
              Explainable Risk Factors & Signals
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {riskFactors.length > 0 ? (
                riskFactors.map((rf, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', padding: '8px 12px', borderRadius: '6px', backgroundColor: '#fef2f2', border: '1px solid #fecaca', fontSize: '0.82rem', color: '#991b1b' }}>
                    <AlertTriangle size={15} style={{ flexShrink: 0, marginTop: '2px' }} />
                    <span>{rf}</span>
                  </div>
                ))
              ) : (
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', borderRadius: '6px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0', fontSize: '0.82rem', color: '#065f46' }}>
                  <CheckCircle2 size={15} color="#10b981" />
                  <span>No critical risk flags detected. Milestone and task velocity meet department benchmarks.</span>
                </div>
              )}
            </div>
          </div>

          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '8px' }}>
              Actionable Recommendations
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {recommendations.length > 0 ? (
                recommendations.map((rec, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', padding: '8px 12px', borderRadius: '6px', backgroundColor: '#f8fafc', border: '1px solid #e2e8f0', fontSize: '0.82rem', color: 'var(--text-main)' }}>
                    <TrendingUp size={15} color="#2563eb" style={{ flexShrink: 0, marginTop: '2px' }} />
                    <span>{rec}</span>
                  </div>
                ))
              ) : (
                <div style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                  Continue regular progress tracking and attend scheduled reviews.
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Formula Weights Reference Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Health Scoring Model Configuration</h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
              Standard weights approved by Department Academic Council
            </p>
          </div>
        </div>

        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Factor</th>
                <th>Metric Evaluated</th>
                <th>Assigned Weight</th>
                <th>Project Component Score</th>
                <th>Weighted Contribution</th>
              </tr>
            </thead>
            <tbody>
              {factorData.map((f, i) => {
                const wFloat = parseFloat(f.weight) / 100 || 0;
                const weightedVal = f.weighted_score !== undefined ? f.weighted_score : (f.score * wFloat).toFixed(1);
                return (
                  <tr key={f.key || f.name || i}>
                    <td><strong>{f.name}</strong></td>
                    <td style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                      {f.detail || (
                        f.name.includes('Milestone') ? 'Scheduled deliverable completion vs target dates' :
                        f.name.includes('Task') ? 'Individual task completion ratio' :
                        f.name.includes('Timeliness') ? 'Absence of late submissions' :
                        f.name.includes('Review') ? 'Average marks scored across conducted reviews' :
                        f.name.includes('GitHub') || f.name.includes('Git') ? 'Commit regularity and days since last commit' :
                        f.name.includes('Feedback') ? 'Faculty supervisor ratings and sentiment' :
                        'Recent activity velocity and momentum'
                      )}
                    </td>
                    <td><span className="badge badge-gray">{f.weight}</span></td>
                    <td>
                      <span style={{ fontWeight: 700, color: getScoreColor(f.score) }}>{f.score} / 100</span>
                    </td>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--text-main)' }}>+{weightedVal} pts</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
