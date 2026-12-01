import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { 
  FolderKanban, 
  ShieldCheck, 
  AlertTriangle, 
  AlertCircle, 
  Clock, 
  FileText, 
  Award, 
  ArrowRight,
  CheckCircle,
  ExternalLink
} from 'lucide-react';

export const GuideDashboard = () => {
  const [overview, setOverview] = useState(null);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchGuideData();
  }, []);

  const fetchGuideData = async (isPolling = false) => {
    try {
      if (!isPolling) setLoading(true);
      const [ovRes, prjRes] = await Promise.all([
        api.get('/analytics/guide-overview'),
        api.get('/projects/')
      ]);
      setOverview(ovRes.data);
      setProjects(prjRes.data);
    } catch (err) {
      if (!isPolling) console.error(err);
    } finally {
      if (!isPolling) setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="page-body">
        <p style={{ color: 'var(--text-soft)' }}>Loading guide portal...</p>
      </div>
    );
  }

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Project Guide Dashboard</h1>
          <p className="page-subtitle">
            Academic supervision, milestone reviews, evaluation scoring, and risk monitoring.
          </p>
        </div>
        <div>
          <button 
            onClick={() => navigate('/reviews')}
            className="btn btn-primary"
          >
            <Award size={16} />
            Schedule Committee Review
          </button>
        </div>
      </div>

      {/* Guide KPIs */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Assigned Projects</span>
            <FolderKanban size={18} color="#2563eb" />
          </div>
          <div className="kpi-value">{overview?.assigned_projects_count || projects.length}</div>
          <div className="kpi-footer">Under your mentorship</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Healthy Projects</span>
            <ShieldCheck size={18} color="#10b981" />
          </div>
          <div className="kpi-value" style={{ color: '#10b981' }}>{overview?.healthy_count || 0}</div>
          <div className="kpi-footer">Progress on track</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Needs Attention</span>
            <AlertTriangle size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value" style={{ color: '#f59e0b' }}>{overview?.needs_attention_count || 0}</div>
          <div className="kpi-footer">Mild milestone lag</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">At-Risk Alerts</span>
            <AlertCircle size={18} color="#ef4444" />
          </div>
          <div className="kpi-value" style={{ color: '#ef4444' }}>{overview?.at_risk_count || 0}</div>
          <div className="kpi-footer">Urgent intervention required</div>
        </div>
      </div>

      {/* Main Grid: Projects Table and Pending Submissions */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
        
        {/* Projects Under Supervision */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <FolderKanban size={20} color="#2563eb" />
              Assigned Projects Matrix
            </h3>
            <span style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
              Click any project to inspect AI Health, Contribution, Tasks & Code.
            </span>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Project ID & Title</th>
                  <th>Domain</th>
                  <th>Health Score</th>
                  <th>Status</th>
                  <th>Team Size</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {projects.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div style={{ fontWeight: 700, color: '#2563eb' }}>{p.project_id}</div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-main)', maxWidth: '400px' }}>{p.title}</div>
                    </td>
                    <td>{p.domain}</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 800, fontSize: '0.95rem', color: p.health_score >= 75 ? '#10b981' : p.health_score >= 50 ? '#f59e0b' : '#ef4444' }}>
                          {p.health_score || 75}
                        </span>
                        <StatusBadge status={p.health_category || 'HEALTHY'} type="health" />
                      </div>
                    </td>
                    <td>
                      <StatusBadge status={p.status} />
                    </td>
                    <td>{p.team_members_count} students</td>
                    <td>
                      <button 
                        onClick={() => navigate(`/projects/${p.project_id}`)}
                        className="btn btn-secondary btn-sm"
                      >
                        Inspect <ArrowRight size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Pending Submissions Waiting for Review */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <FileText size={20} color="#f59e0b" />
              Pending Student Deliverables Awaiting Grading
            </h3>
            <span className="badge badge-attention">
              {overview?.pending_submissions_count || 0} Pending
            </span>
          </div>

          {overview?.recent_submissions && overview.recent_submissions.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {overview.recent_submissions.map((sub) => (
                <div key={sub._id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 16px', borderRadius: 'var(--radius-md)', backgroundColor: '#f8fafc', border: '1px solid var(--border-light)' }}>
                  <div>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{sub.title}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>
                      Project: <strong>{sub.project_id}</strong> • Submitted by: {sub.submitted_by_name} • <span style={{ color: sub.is_late ? '#ef4444' : '#10b981', fontWeight: 600 }}>{sub.timeliness_label}</span>
                    </div>
                  </div>
                  <button 
                    onClick={() => navigate(`/projects/${sub.project_id}?tab=submissions`)}
                    className="btn btn-primary btn-sm"
                  >
                    Evaluate & Grade
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ color: 'var(--text-soft)', fontSize: '0.88rem' }}>
              All submitted student deliverables have been reviewed. No pending evaluations!
            </p>
          )}
        </div>

      </div>
    </div>
  );
};
