import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { 
  BarChart3, 
  Download, 
  Printer, 
  FolderKanban, 
  Users, 
  Award, 
  CheckCircle2, 
  AlertTriangle, 
  Clock, 
  Search,
  FileSpreadsheet,
  TrendingUp,
  ShieldCheck
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell, 
  PieChart, 
  Pie, 
  Legend 
} from 'recharts';

export const ReportsPage = () => {
  const [summary, setSummary] = useState(null);
  const [projectsReport, setProjectsReport] = useState([]);
  const [facultyWorkload, setFacultyWorkload] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [activeTab, setActiveTab] = useState('projects'); // 'projects' | 'faculty' | 'stages'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStage, setSelectedStage] = useState('ALL');
  const [downloadingCsv, setDownloadingCsv] = useState(false);

  const { user, role } = useAuth();

  useEffect(() => {
    fetchReportData();
  }, []);

  const fetchReportData = async () => {
    try {
      setLoading(true);
      const [sumRes, projRes, facRes] = await Promise.all([
        api.get('/reports/summary'),
        api.get('/reports/projects'),
        api.get('/reports/faculty-workload')
      ]);
      setSummary(sumRes.data);
      setProjectsReport(projRes.data);
      setFacultyWorkload(facRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadCsv = async (reportType) => {
    try {
      setDownloadingCsv(true);
      const res = await api.get(`/reports/export/csv?report_type=${reportType}`, {
        responseType: 'blob'
      });
      const blob = new Blob([res.data], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${reportType}_report_${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Failed to export CSV: ' + (err.response?.data?.detail || err.message));
    } finally {
      setDownloadingCsv(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  // Filter projects
  const filteredProjects = projectsReport.filter(p => {
    if (selectedStage !== 'ALL' && p.current_stage !== selectedStage) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchId = p.project_id?.toLowerCase().includes(q);
      const matchTitle = p.title?.toLowerCase().includes(q);
      const matchGuide = p.guide_name?.toLowerCase().includes(q);
      const matchLeader = p.team_leader?.toLowerCase().includes(q);
      const matchDomain = p.domain?.toLowerCase().includes(q);
      if (!matchId && !matchTitle && !matchGuide && !matchLeader && !matchDomain) return false;
    }
    return true;
  });

  if (loading) {
    return (
      <div className="page-body" style={{ textAlign: 'center', padding: '60px' }}>
        <p style={{ color: 'var(--text-soft)', fontWeight: 600 }}>Loading Department Performance Reports...</p>
      </div>
    );
  }

  return (
    <div className="page-body">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Academic & Defense Reports</h1>
          <p className="page-subtitle">
            {summary?.department} • Academic Year {summary?.academic_year} • Departmental Review Audits & Faculty Workload
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <button 
            onClick={() => handleDownloadCsv('projects')} 
            className="btn btn-secondary btn-sm"
            disabled={downloadingCsv}
            title="Download Projects Performance CSV"
          >
            <FileSpreadsheet size={15} color="#10b981" /> Export Projects CSV
          </button>

          <button 
            onClick={() => handleDownloadCsv('faculty')} 
            className="btn btn-secondary btn-sm"
            disabled={downloadingCsv}
            title="Download Faculty Workload CSV"
          >
            <Download size={15} color="#3b82f6" /> Export Faculty CSV
          </button>

          <button 
            onClick={handlePrint} 
            className="btn btn-secondary btn-sm"
            title="Print Current Report View"
          >
            <Printer size={15} /> Print Report
          </button>
        </div>
      </div>

      {/* Summary KPI Cards */}
      <div className="kpi-grid" style={{ marginBottom: '24px' }}>
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Registered Projects</span>
            <FolderKanban size={18} color="#2563eb" />
          </div>
          <div className="kpi-value">{summary?.total_projects || 0}</div>
          <div className="kpi-footer">
            {summary?.personnel?.students || 0} students across active teams
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Department Completion</span>
            <TrendingUp size={18} color="#10b981" />
          </div>
          <div className="kpi-value">{summary?.average_completion_percentage || 0}%</div>
          <div className="kpi-footer">Average milestone progress</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Defense Reviews Conducted</span>
            <Award size={18} color="#8b5cf6" />
          </div>
          <div className="kpi-value">{summary?.reviews_metrics?.total_conducted || 0}</div>
          <div className="kpi-footer">
            Avg Score: <strong>{summary?.reviews_metrics?.average_score || 0} / 100</strong>
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Deliverables Tracked</span>
            <CheckCircle2 size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value">{summary?.submissions_metrics?.total || 0}</div>
          <div className="kpi-footer">
            {summary?.submissions_metrics?.approved || 0} approved • {summary?.submissions_metrics?.late || 0} late
          </div>
        </div>
      </div>

      {/* Health Distribution Banner */}
      <div className="card" style={{ padding: '16px 20px', marginBottom: '24px', backgroundColor: '#ffffff' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
          <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-main)' }}>
            Project Health Distribution
          </span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>
            Dynamic AI evaluation based on milestone deadlines, review marks, and deliverable timeliness
          </span>
        </div>

        <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', borderRadius: '6px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0' }}>
            <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#10b981' }}></span>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#065f46' }}>Healthy:</span>
            <span style={{ fontSize: '1rem', fontWeight: 800, color: '#065f46' }}>{summary?.health_distribution?.healthy || 0}</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', borderRadius: '6px', backgroundColor: '#fffbeb', border: '1px solid #fde68a' }}>
            <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#f59e0b' }}></span>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#92400e' }}>Needs Attention:</span>
            <span style={{ fontSize: '1rem', fontWeight: 800, color: '#92400e' }}>{summary?.health_distribution?.needs_attention || 0}</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', borderRadius: '6px', backgroundColor: '#fef2f2', border: '1px solid #fecaca' }}>
            <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#ef4444' }}></span>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#991b1b' }}>At Risk:</span>
            <span style={{ fontSize: '1rem', fontWeight: 800, color: '#991b1b' }}>{summary?.health_distribution?.at_risk || 0}</span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs" style={{ marginBottom: '20px' }}>
        <button 
          onClick={() => setActiveTab('projects')} 
          className={`tab-btn ${activeTab === 'projects' ? 'active' : ''}`}
        >
          <FolderKanban size={16} /> Project Performance Records ({projectsReport.length})
        </button>

        <button 
          onClick={() => setActiveTab('faculty')} 
          className={`tab-btn ${activeTab === 'faculty' ? 'active' : ''}`}
        >
          <Users size={16} /> Faculty Guide Mentorship Workload ({facultyWorkload.length})
        </button>

        <button 
          onClick={() => setActiveTab('stages')} 
          className={`tab-btn ${activeTab === 'stages' ? 'active' : ''}`}
        >
          <Award size={16} /> Review Defense Stage Distribution
        </button>
      </div>

      {/* TAB 1: PROJECT PERFORMANCE RECORDS */}
      {activeTab === 'projects' && (
        <div className="card">
          <div className="card-header" style={{ flexWrap: 'wrap', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '240px' }}>
              <Search size={16} color="var(--text-soft)" />
              <input 
                type="text" 
                placeholder="Search by ID, title, domain, team leader, or guide..." 
                className="form-input" 
                style={{ padding: '6px 12px', fontSize: '0.85rem' }}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)' }}>Stage:</span>
              <select 
                className="form-select" 
                style={{ width: 'auto', padding: '6px 12px', fontSize: '0.85rem' }}
                value={selectedStage}
                onChange={(e) => setSelectedStage(e.target.value)}
              >
                <option value="ALL">All Stages</option>
                {Array.from({ length: 7 }, (_, i) => `Review ${i}`).map(st => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Project Code & Title</th>
                  <th>Domain</th>
                  <th>Team Leader & Size</th>
                  <th>Faculty Guide</th>
                  <th>Current Defense Stage</th>
                  <th>Health Status</th>
                  <th>Completion</th>
                  <th>Latest Defense Score</th>
                  <th>Advisor Ack</th>
                </tr>
              </thead>
              <tbody>
                {filteredProjects.map((p) => (
                  <tr key={p.project_id}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>
                        <a href={`/projects/${p.project_id}`} style={{ color: 'var(--primary)', textDecoration: 'none' }}>
                          {p.project_id}
                        </a>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>
                        {p.title.slice(0, 40)}{p.title.length > 40 ? '...' : ''}
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-gray">{p.domain}</span>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{p.team_leader}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{p.team_size} members</div>
                    </td>
                    <td>
                      <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{p.guide_name}</span>
                    </td>
                    <td>
                      <span className="badge badge-blue" style={{ fontWeight: 700 }}>
                        {p.current_stage}
                      </span>
                    </td>
                    <td>
                      <span className={`badge ${
                        p.health_category === 'HEALTHY' ? 'badge-healthy' :
                        p.health_category === 'NEEDS ATTENTION' ? 'badge-attention' : 'badge-risk'
                      }`}>
                        {p.health_category} ({p.health_score})
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ flex: 1, backgroundColor: '#e2e8f0', height: '6px', borderRadius: '3px', width: '50px' }}>
                          <div style={{ 
                            width: `${p.completion_percentage}%`, 
                            backgroundColor: p.completion_percentage > 70 ? '#10b981' : p.completion_percentage > 40 ? '#3b82f6' : '#f59e0b',
                            height: '100%',
                            borderRadius: '3px'
                          }}></div>
                        </div>
                        <span style={{ fontSize: '0.8rem', fontWeight: 700 }}>{p.completion_percentage}%</span>
                      </div>
                    </td>
                    <td>
                      {p.latest_review_score !== null && p.latest_review_score !== undefined ? (
                        <span style={{ fontWeight: 800, color: '#10b981' }}>{p.latest_review_score} / 100</span>
                      ) : (
                        <span style={{ color: 'var(--text-soft)', fontSize: '0.8rem' }}>Pending</span>
                      )}
                    </td>
                    <td>
                      {p.class_advisor_acknowledged ? (
                        <span style={{ color: '#10b981', fontSize: '0.78rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '3px' }}>
                          <CheckCircle2 size={14} /> Verified
                        </span>
                      ) : (
                        <span style={{ color: '#f59e0b', fontSize: '0.78rem', fontWeight: 600 }}>
                          Pending
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
                {filteredProjects.length === 0 && (
                  <tr>
                    <td colSpan="9" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                      No projects matched the search or stage filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: FACULTY GUIDE MENTORSHIP WORKLOAD */}
      {activeTab === 'faculty' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Faculty Mentorship Allocation & Workload</h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Department guide quota limits, active project commitments, and deliverable review bottlenecks
              </p>
            </div>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Faculty Member</th>
                  <th>Designation & Specialization</th>
                  <th>Mentorship Quota</th>
                  <th>Assigned Projects</th>
                  <th>Available Slots</th>
                  <th>Projects Health Breakdown</th>
                  <th>Pending Deliverable Reviews</th>
                  <th>Mentorship Status</th>
                </tr>
              </thead>
              <tbody>
                {facultyWorkload.map((f) => (
                  <tr key={f.guide_id}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{f.full_name}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{f.email}</div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{f.designation}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{f.specialization}</div>
                    </td>
                    <td>
                      <span style={{ fontWeight: 700 }}>{f.max_capacity} projects</span>
                    </td>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--primary)', fontSize: '0.95rem' }}>
                        {f.current_assigned}
                      </span>
                    </td>
                    <td>
                      <span style={{ 
                        fontWeight: 700, 
                        color: f.available_slots > 0 ? '#10b981' : '#ef4444' 
                      }}>
                        {f.available_slots} slots
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '6px', fontSize: '0.75rem' }}>
                        <span style={{ color: '#10b981', fontWeight: 600 }}>{f.healthy_count}H</span> • 
                        <span style={{ color: '#f59e0b', fontWeight: 600 }}>{f.attention_count}A</span> • 
                        <span style={{ color: '#ef4444', fontWeight: 600 }}>{f.at_risk_count}R</span>
                      </div>
                    </td>
                    <td>
                      {f.pending_deliverables_count > 0 ? (
                        <span className="badge badge-attention">
                          {f.pending_deliverables_count} Pending
                        </span>
                      ) : (
                        <span style={{ color: '#10b981', fontSize: '0.8rem', fontWeight: 600 }}>
                          Up to date
                        </span>
                      )}
                    </td>
                    <td>
                      <span className={`badge ${f.available_slots > 0 ? 'badge-healthy' : 'badge-gray'}`}>
                        {f.available_slots > 0 ? 'Available' : 'Full Capacity'}
                      </span>
                    </td>
                  </tr>
                ))}
                {facultyWorkload.length === 0 && (
                  <tr>
                    <td colSpan="8" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                      No faculty guides found for this department.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: REVIEW DEFENSE STAGE DISTRIBUTION */}
      {activeTab === 'stages' && summary?.stage_breakdown && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '20px' }}>
            {/* Stages Bar Chart */}
            <div className="card" style={{ padding: '20px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '14px' }}>
                Projects per Defense Stage
              </h3>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart 
                    data={Object.entries(summary.stage_breakdown).map(([stage, count]) => ({ stage, count }))}
                    margin={{ top: 10, right: 20, left: -10, bottom: 20 }}
                  >
                    <XAxis dataKey="stage" stroke="#94a3b8" fontSize={11} tickLine={false} />
                    <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} />
                    <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Health Distribution Pie Chart */}
            <div className="card" style={{ padding: '20px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '14px' }}>
                Department Health Distribution
              </h3>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer width="100%" height={260}>
                  <PieChart>
                    <Pie
                      data={[
                        { name: 'Healthy', value: summary.health_distribution?.healthy || 0, color: '#10b981' },
                        { name: 'Needs Attention', value: summary.health_distribution?.needs_attention || 0, color: '#f59e0b' },
                        { name: 'At Risk', value: summary.health_distribution?.at_risk || 0, color: '#ef4444' }
                      ]}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={75}
                      label={({ name, value }) => value > 0 ? `${name}: ${value}` : ''}
                      fontSize={11}
                    >
                      <Cell fill="#10b981" />
                      <Cell fill="#f59e0b" />
                      <Cell fill="#ef4444" />
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} />
                    <Legend wrapperStyle={{ fontSize: '0.8rem' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Detailed Funnel Table */}
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '12px' }}>
              Sequential Academic Stage Progression Breakdown
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {Object.entries(summary.stage_breakdown).map(([stage, count]) => {
                const perc = summary.total_projects > 0 ? Math.round((count / summary.total_projects) * 100) : 0;
                return (
                  <div key={stage} style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                    <div style={{ width: '120px', fontWeight: 700, fontSize: '0.88rem', color: 'var(--text-main)' }}>
                      {stage}
                    </div>

                    <div style={{ flex: 1, backgroundColor: '#f1f5f9', height: '20px', borderRadius: '6px', overflow: 'hidden' }}>
                      <div style={{ 
                        width: `${Math.max(perc, count > 0 ? 3 : 0)}%`, 
                        backgroundColor: '#2563eb', 
                        height: '100%', 
                        borderRadius: '6px',
                        transition: 'width 0.4s ease'
                      }}></div>
                    </div>

                    <div style={{ width: '110px', textAlign: 'right', fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-soft)' }}>
                      {count} projects ({perc}%)
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
