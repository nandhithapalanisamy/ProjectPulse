import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { FolderKanban, Search, Filter, Plus, ArrowRight, GitBranch } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const ProjectsListPage = () => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [domainFilter, setDomainFilter] = useState('ALL');

  const { role } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects/');
      setProjects(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const filtered = projects.filter((p) => {
    if (search) {
      const q = search.toLowerCase();
      const match = p.title?.toLowerCase().includes(q) || 
                    p.project_id?.toLowerCase().includes(q) || 
                    p.guide_name?.toLowerCase().includes(q) || 
                    p.domain?.toLowerCase().includes(q);
      if (!match) return false;
    }
    if (statusFilter !== 'ALL' && p.status !== statusFilter) return false;
    if (domainFilter !== 'ALL' && p.domain !== domainFilter) return false;
    return true;
  });

  const domains = Array.from(new Set(projects.map((p) => p.domain))).filter(Boolean);

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Project Registry</h1>
          <p className="page-subtitle">
            All registered final year capstone & research projects across CSE & AIML.
          </p>
        </div>
        <button onClick={() => navigate('/projects/new')} className="btn btn-primary">
          <Plus size={16} /> Register New Project
        </button>
      </div>

      <div className="card">
        {/* Search & Filter Bar */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '20px', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: '260px' }}>
            <Search size={16} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
            <input 
              type="text" 
              placeholder="Search projects by title, code, domain, or guide..." 
              className="form-input" 
              style={{ paddingLeft: '38px' }}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <select 
            className="form-select" 
            style={{ width: 'auto' }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="ALL">All Statuses</option>
            <option value="In Progress">In Progress</option>
            <option value="Approved">Approved</option>
            <option value="Needs Attention">Needs Attention</option>
            <option value="At Risk">At Risk</option>
            <option value="Pending Approval">Pending Approval</option>
            <option value="Completed">Completed</option>
          </select>

          <select 
            className="form-select" 
            style={{ width: 'auto' }}
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value)}
          >
            <option value="ALL">All Domains</option>
            {domains.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>

        {/* Projects Table */}
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Project ID</th>
                <th>Title & Domain</th>
                <th>Assigned Guide</th>
                <th>Health Score</th>
                <th>Progress</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr key={p.id}>
                  <td>
                    <span style={{ fontWeight: 800, color: '#2563eb', fontFamily: 'var(--font-mono)' }}>
                      {p.project_id}
                    </span>
                  </td>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)', maxWidth: '340px' }}>
                      {p.title}
                    </div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>
                      {p.domain} • {p.team_members_count} members
                    </div>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{p.guide_name || 'Unassigned'}</div>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ 
                        fontWeight: 800, 
                        color: p.health_score >= 75 ? '#10b981' : p.health_score >= 50 ? '#f59e0b' : '#ef4444' 
                      }}>
                        {p.health_score ?? 75}
                      </span>
                      <StatusBadge status={p.health_category || 'HEALTHY'} type="health" />
                    </div>
                  </td>
                  <td style={{ minWidth: '110px' }}>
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
