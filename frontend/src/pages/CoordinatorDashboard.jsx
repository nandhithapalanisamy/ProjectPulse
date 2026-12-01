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
  Users, 
  Search, 
  Filter, 
  Award,
  ArrowRight,
  BarChart2,
  PieChart as PieIcon,
  Plus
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

export const CoordinatorDashboard = () => {
  const [overview, setOverview] = useState(null);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters & Search
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [healthFilter, setHealthFilter] = useState('ALL');
  const [domainFilter, setDomainFilter] = useState('ALL');

  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async (isPolling = false) => {
    try {
      if (!isPolling) setLoading(true);
      const [ovRes, prjRes] = await Promise.all([
        api.get('/analytics/coordinator-overview'),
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

  const filteredProjects = projects.filter((p) => {
    if (search) {
      const q = search.toLowerCase();
      const matchTitle = p.title?.toLowerCase().includes(q);
      const matchId = p.project_id?.toLowerCase().includes(q);
      const matchGuide = p.guide_name?.toLowerCase().includes(q);
      const matchDomain = p.domain?.toLowerCase().includes(q);
      if (!matchTitle && !matchId && !matchGuide && !matchDomain) return false;
    }

    if (statusFilter !== 'ALL' && p.status !== statusFilter) return false;
    if (healthFilter !== 'ALL' && (p.health_category || '').toUpperCase() !== healthFilter.toUpperCase()) return false;
    if (domainFilter !== 'ALL' && p.domain !== domainFilter) return false;

    return true;
  });

  const domains = Array.from(new Set(projects.map((p) => p.domain))).filter(Boolean);

  if (loading) {
    return (
      <div className="page-body">
        <p style={{ color: 'var(--text-soft)' }}>Loading department project analytics...</p>
      </div>
    );
  }

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Project Coordinator Console</h1>
          <p className="page-subtitle">
            Centralized academic project monitoring, explainable health diagnostics, and faculty workloads.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button 
            onClick={() => navigate('/reviews')}
            className="btn btn-secondary"
          >
            <Award size={16} />
            Review Panels
          </button>
          <button 
            onClick={() => navigate('/projects/new')}
            className="btn btn-primary"
          >
            <Plus size={16} />
            Register New Project
          </button>
        </div>
      </div>

      {/* Pending Review 0 Approval Action Banner */}
      {projects.filter(p => !p.review_0_approved || p.status === 'Pending Approval').length > 0 && (
        <div style={{
          backgroundColor: '#eff6ff',
          border: '1px solid #bfdbfe',
          borderRadius: 'var(--radius-lg)',
          padding: '16px 20px',
          marginBottom: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '16px',
          flexWrap: 'wrap'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ width: '40px', height: '40px', borderRadius: '10px', backgroundColor: '#dbeafe', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#2563eb' }}>
              <Award size={22} />
            </div>
            <div>
              <div style={{ fontWeight: 700, color: '#1e40af', fontSize: '0.95rem' }}>
                Review 0 Title / Proposal Approvals Required
              </div>
              <div style={{ fontSize: '0.82rem', color: '#3b82f6', marginTop: '2px' }}>
                {projects.filter(p => !p.review_0_approved || p.status === 'Pending Approval').length} project(s) awaiting academic coordinator verification & approval before unlocking Review 1.
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            {projects.filter(p => !p.review_0_approved || p.status === 'Pending Approval').slice(0, 3).map(p => (
              <button
                key={p.id}
                onClick={() => navigate(`/projects/${p.project_id}`)}
                className="btn btn-primary btn-sm"
                style={{ fontSize: '0.78rem', padding: '6px 12px' }}
              >
                Review {p.project_id} <ArrowRight size={13} />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Total Projects</span>
            <FolderKanban size={18} color="#2563eb" />
          </div>
          <div className="kpi-value">{overview?.total_projects || projects.length}</div>
          <div className="kpi-footer">{overview?.active_projects} active cycles</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Healthy Projects</span>
            <ShieldCheck size={18} color="#10b981" />
          </div>
          <div className="kpi-value" style={{ color: '#10b981' }}>{overview?.healthy_projects || 0}</div>
          <div className="kpi-footer">Score &gt;= 75</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Needs Attention</span>
            <AlertTriangle size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value" style={{ color: '#f59e0b' }}>{overview?.needs_attention || 0}</div>
          <div className="kpi-footer">Score 50 - 74</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">At-Risk Projects</span>
            <AlertCircle size={18} color="#ef4444" />
          </div>
          <div className="kpi-value" style={{ color: '#ef4444' }}>{overview?.at_risk || 0}</div>
          <div className="kpi-footer">Immediate review needed</div>
        </div>
      </div>

      {/* Charts Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px', marginBottom: '28px' }}>
        {/* Chart 1: Project Health Distribution */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <PieIcon size={18} color="#2563eb" />
              Project Health Distribution
            </h3>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>Department Census</span>
          </div>
          <div style={{ height: '260px', width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={overview?.health_distribution || []}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {(overview?.health_distribution || []).map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend verticalAlign="bottom" height={36} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Faculty Guide Workload */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <Users size={18} color="#2563eb" />
              Faculty Guide Workload Distribution
            </h3>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>Active Mentorships</span>
          </div>
          <div style={{ height: '260px', width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview?.guide_workload || []}>
                <XAxis dataKey="guide_name" tick={{ fontSize: 11 }} interval={0} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="project_count" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Assigned Projects" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Projects Search, Filter & Master Table */}
      <div className="card">
        <div className="card-header" style={{ flexWrap: 'wrap', gap: '14px' }}>
          <div>
            <h3 className="card-title">
              <FolderKanban size={20} color="#2563eb" />
              Department Projects Registry
            </h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)', marginTop: '2px' }}>
              Showing {filteredProjects.length} of {projects.length} academic projects
            </p>
          </div>

          {/* Search Bar */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: '260px' }}>
            <div style={{ position: 'relative', width: '100%' }}>
              <Search size={16} color="#94a3b8" style={{ position: 'absolute', left: '10px', top: '10px' }} />
              <input 
                type="text"
                placeholder="Search title, ID, guide, domain..."
                className="form-input"
                style={{ paddingLeft: '34px', paddingBottom: '7px', paddingTop: '7px', fontSize: '0.84rem' }}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Filter Controls */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', padding: '14px 18px', backgroundColor: '#f8fafc', borderRadius: 'var(--radius-md)', marginBottom: '16px', border: '1px solid var(--border-light)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.82rem', color: 'var(--text-soft)' }}>
            <Filter size={14} />
            <span>Filters:</span>
          </div>

          {/* Status Filter */}
          <select 
            value={statusFilter} 
            onChange={(e) => setStatusFilter(e.target.value)}
            className="form-select"
            style={{ width: 'auto', padding: '6px 12px', fontSize: '0.82rem' }}
          >
            <option value="ALL">All Project Statuses</option>
            <option value="In Progress">In Progress</option>
            <option value="Approved">Approved</option>
            <option value="Needs Attention">Needs Attention</option>
            <option value="At Risk">At Risk</option>
            <option value="Pending Approval">Pending Approval</option>
            <option value="Completed">Completed</option>
          </select>

          {/* Health Filter */}
          <select 
            value={healthFilter} 
            onChange={(e) => setHealthFilter(e.target.value)}
            className="form-select"
            style={{ width: 'auto', padding: '6px 12px', fontSize: '0.82rem' }}
          >
            <option value="ALL">All Health Categories</option>
            <option value="HEALTHY">Healthy (75-100)</option>
            <option value="NEEDS_ATTENTION">Needs Attention (50-74)</option>
            <option value="AT_RISK">At Risk (0-49)</option>
          </select>

          {/* Domain Filter */}
          <select 
            value={domainFilter} 
            onChange={(e) => setDomainFilter(e.target.value)}
            className="form-select"
            style={{ width: 'auto', padding: '6px 12px', fontSize: '0.82rem' }}
          >
            <option value="ALL">All Technical Domains</option>
            {domains.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>

        {/* Master Project Table */}
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Project ID</th>
                <th>Project Title & Domain</th>
                <th>Guide</th>
                <th>Health Score</th>
                <th>Progress</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredProjects.map((p) => (
                <tr key={p.id}>
                  <td>
                    <span style={{ fontWeight: 800, color: '#2563eb', fontFamily: 'var(--font-mono)', fontSize: '0.84rem' }}>
                      {p.project_id}
                    </span>
                  </td>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)', maxWidth: '340px' }}>
                      {p.title}
                    </div>
                    <div style={{ fontSize: '0.76rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                      {p.domain} • Year: {p.academic_year} (Sem {p.semester})
                    </div>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{p.guide_name || 'Unassigned'}</div>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ 
                        fontWeight: 800, 
                        fontSize: '1rem',
                        color: p.health_score >= 75 ? '#10b981' : p.health_score >= 50 ? '#f59e0b' : '#ef4444' 
                      }}>
                        {p.health_score ?? 75}
                      </span>
                      <StatusBadge status={p.health_category || 'HEALTHY'} type="health" />
                    </div>
                  </td>
                  <td style={{ minWidth: '120px' }}>
                    <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-soft)', marginBottom: '4px' }}>
                      {p.completion_percentage}%
                    </div>
                    <div className="progress-bar-bg" style={{ height: '6px' }}>
                      <div className="progress-bar-fill" style={{ width: `${p.completion_percentage}%`, backgroundColor: '#3b82f6', height: '100%' }} />
                    </div>
                  </td>
                  <td>
                    <StatusBadge status={p.status} />
                  </td>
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
    </div>
  );
};
