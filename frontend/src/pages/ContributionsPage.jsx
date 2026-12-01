import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { 
  Users, 
  Award, 
  CheckSquare, 
  FileText, 
  GitCommit, 
  AlertTriangle, 
  CheckCircle2, 
  TrendingUp,
  UserCheck,
  Percent
} from 'lucide-react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Legend 
} from 'recharts';
import { useAuth } from '../context/AuthContext';

export const ContributionsPage = () => {
  const [searchParams] = useSearchParams();
  const urlProjectId = searchParams.get('project_id');

  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [teamMembers, setTeamMembers] = useState([]);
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
        loadContributions(targetId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadContributions = async (pId) => {
    try {
      const [cRes, teamRes] = await Promise.all([
        api.get(`/contributions/project/${pId}`),
        api.get(`/teams/${pId}`).catch(() => ({ data: { members: [] } }))
      ]);
      setAnalysis(cRes.data);
      setTeamMembers(teamRes.data?.members || []);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    loadContributions(pId);
  };

  const COLORS = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4'];

  const memberContributions = analysis?.member_contributions || analysis?.students || [];

  const totalScore = memberContributions.reduce((acc, m) => acc + (m.score || 0), 0);

  // Chart 1: Pie data
  const pieData = memberContributions.map(m => {
    let val = m.contribution_percentage;
    if (val === undefined || val === null) {
      val = totalScore > 0 
        ? Math.round((m.score / totalScore) * 1000) / 10 
        : (memberContributions.length > 0 ? Math.round(1000 / memberContributions.length) / 10 : 0);
    }
    return {
      name: m.student_name || 'Student',
      value: val
    };
  });

  // Chart 2: Multi-factor Bar data
  const barData = memberContributions.map(m => ({
    name: (m.student_name || 'Student').split(' ')[0],
    Tasks: m.tasks_completed ?? m.evidence?.tasks_completed ?? 0,
    Deliverables: m.submissions_count ?? m.evidence?.submissions_made ?? 0,
    Commits: m.commits_count ?? m.evidence?.github_commits ?? 0
  }));

  const isImbalanced = Boolean(
    analysis?.is_uneven_warning || 
    analysis?.balance_status?.includes('Imbalance') || 
    analysis?.balance_status?.includes('Free-rider') || 
    analysis?.balance_status?.includes('Uneven')
  );

  const balanceStatus = analysis?.balance_status || 
    (analysis?.is_uneven_warning ? 'Uneven Workload Detected' : 'Balanced Distribution');

  const balanceExplanation = analysis?.balance_explanation || 
    analysis?.warning_message || 
    'All team members demonstrate proportionate execution across project deliverables.';

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Individual Student Contribution Analysis</h1>
          <p className="page-subtitle">
            Auditing individual accountability, task execution, document submissions, and code commits across team members.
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

      {/* Balance Indicator Banner */}
      <div style={{ 
        padding: '16px 20px', 
        backgroundColor: isImbalanced ? '#fffbeb' : '#f0fdf4', 
        border: `1px solid ${isImbalanced ? '#fde68a' : '#bbf7d0'}`, 
        borderRadius: '8px', 
        marginBottom: '22px', 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {isImbalanced ? (
            <AlertTriangle size={24} color="#d97706" />
          ) : (
            <CheckCircle2 size={24} color="#16a34a" />
          )}
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.95rem', color: isImbalanced ? '#92400e' : '#166534' }}>
              Workload Balance: {balanceStatus}
            </div>
            <div style={{ fontSize: '0.82rem', color: isImbalanced ? '#b45309' : '#15803d' }}>
              {balanceExplanation}
            </div>
          </div>
        </div>

        <span className={`badge ${isImbalanced ? 'badge-attention' : 'badge-healthy'}`} style={{ padding: '6px 14px', fontSize: '0.85rem' }}>
          {analysis?.variance_score !== undefined && analysis?.variance_score !== null ? `Variance: ${analysis.variance_score.toFixed(1)}%` : 'Active Roster'}
        </span>
      </div>

      {/* Visualizations Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px', marginBottom: '24px' }}>
        {/* Pie Chart: Percentage Share */}
        <div className="card" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '16px' }}>
            Overall Contribution Percentage Share
          </h3>

          {pieData.length > 0 ? (
            <div style={{ width: '100%', height: 260 }}>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label={({ name, value }) => `${name.split(' ')[0]} ${value}%`}
                    fontSize={11}
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip 
                    formatter={(val) => [`${val}%`, 'Contribution']}
                    contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} 
                  />
                  <Legend wrapperStyle={{ fontSize: '0.8rem', paddingTop: '10px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div style={{ padding: '60px', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
              No team members enrolled for this project.
            </div>
          )}
        </div>

        {/* Grouped Bar Chart: Multi-Factor Workload */}
        <div className="card" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '16px' }}>
            Multi-Factor Output (Tasks, Deliverables, Commits)
          </h3>

          {barData.length > 0 ? (
            <div style={{ width: '100%', height: 260 }}>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={barData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} allowDecimals={false} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} 
                  />
                  <Legend wrapperStyle={{ fontSize: '0.8rem' }} />
                  <Bar dataKey="Tasks" fill="#2563eb" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="Deliverables" fill="#10b981" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="Commits" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div style={{ padding: '60px', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
              No activity breakdown available.
            </div>
          )}
        </div>
      </div>

      {/* Individual Breakdown Cards */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Individual Student Accountability Audit</h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
              Breakdown used for viva assessment, individual marks entry, and defense evaluation
            </p>
          </div>
        </div>

        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Student Member</th>
                <th>Team Role</th>
                <th>Overall Contribution</th>
                <th>Tasks Completed</th>
                <th>Deliverables Uploaded</th>
                <th>GitHub Commits</th>
                <th>Accountability Status</th>
              </tr>
            </thead>
            <tbody>
              {memberContributions.map((m, i) => {
                const teamMember = teamMembers.find(t => t.student_id === m.student_id);
                const roleLabel = m.role || teamMember?.role || (i === 0 ? 'Team Leader' : 'Developer');
                let pct = m.contribution_percentage;
                if (pct === undefined || pct === null) {
                  pct = totalScore > 0 ? Math.round((m.score / totalScore) * 1000) / 10 : 0;
                }
                const isUnderperforming = pct < 15 || m.indicator === 'LOW';
                const tasksCompleted = m.tasks_completed ?? m.evidence?.tasks_completed ?? 0;
                const tasksAssigned = m.tasks_assigned ?? m.evidence?.tasks_assigned ?? 0;
                const deliverables = m.submissions_count ?? m.evidence?.submissions_made ?? 0;
                const commits = m.commits_count ?? m.evidence?.github_commits ?? 0;
                const badgeClass = m.indicator === 'HIGH' ? 'badge-healthy' : (m.indicator === 'LOW' || isUnderperforming ? 'badge-risk' : 'badge-attention');
                const badgeLabel = m.indicator === 'HIGH' ? 'Strong Contributor' : (m.indicator === 'LOW' || isUnderperforming ? 'Underperforming' : 'Moderate Contributor');
                return (
                  <tr key={m.student_id || i}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{m.student_name}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{m.roll_number || m.email || `Student ${i+1}`}</div>
                    </td>
                    <td>
                      <span className="badge badge-gray" style={{ fontWeight: 600 }}>{roleLabel}</span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ flex: 1, backgroundColor: '#e2e8f0', height: '8px', borderRadius: '4px', width: '60px' }}>
                          <div style={{ 
                            width: `${Math.min(100, Math.max(0, pct))}%`, 
                            backgroundColor: COLORS[i % COLORS.length],
                            height: '100%',
                            borderRadius: '4px'
                          }}></div>
                        </div>
                        <span style={{ fontWeight: 800, fontSize: '0.9rem' }}>{pct}%</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.85rem' }}>
                        <CheckSquare size={14} color="#2563eb" />
                        <span style={{ fontWeight: 600 }}>{tasksCompleted}</span>
                        <span style={{ color: 'var(--text-soft)', fontSize: '0.78rem' }}>/ {tasksAssigned}</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.85rem' }}>
                        <FileText size={14} color="#10b981" />
                        <span style={{ fontWeight: 600 }}>{deliverables}</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.85rem' }}>
                        <GitCommit size={14} color="#f59e0b" />
                        <span style={{ fontWeight: 600 }}>{commits}</span>
                      </div>
                    </td>
                    <td>
                      <span className={`badge ${badgeClass}`}>
                        {badgeLabel}
                      </span>
                    </td>
                  </tr>
                );
              })}
              {memberContributions.length === 0 && (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                    No member contribution records available for this project.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
