import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { FileText, Download, CheckCircle, Clock, ExternalLink } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const SubmissionsPage = () => {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);

  const { user, role } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects/');
      setProjects(res.data);
      if (res.data.length > 0) {
        const firstId = res.data[0].project_id;
        setSelectedProjectId(firstId);
        fetchSubmissionsForProject(firstId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchSubmissionsForProject = async (pId) => {
    try {
      const res = await api.get(`/submissions/project/${pId}`);
      setSubmissions(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    fetchSubmissionsForProject(pId);
  };

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Document Submissions & Deliverables</h1>
          <p className="page-subtitle">Department audit of project reports, code archives, and timestamps.</p>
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
              <option key={p.id} value={p.project_id}>{p.project_id} - {p.title.slice(0, 35)}...</option>
            ))}
          </select>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Deliverable Title</th>
                <th>Version</th>
                <th>Target Milestone</th>
                <th>Author</th>
                <th>Timeliness</th>
                <th>Faculty Decision</th>
                <th>Marks</th>
                <th>File Document</th>
              </tr>
            </thead>
            <tbody>
              {submissions.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{s.title}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{s.file_name}</div>
                  </td>
                  <td><span className="badge badge-gray">v{s.version}</span></td>
                  <td>{s.milestone_title || 'Deliverable Target'}</td>
                  <td>{s.submitted_by_name}</td>
                  <td>
                    <span style={{ 
                      fontSize: '0.78rem', 
                      fontWeight: 700, 
                      color: s.is_late ? '#ef4444' : '#10b981',
                      backgroundColor: s.is_late ? '#fef2f2' : '#ecfdf5',
                      padding: '4px 8px',
                      borderRadius: '4px'
                    }}>
                      {s.timeliness_label}
                    </span>
                  </td>
                  <td><StatusBadge status={s.status} /></td>
                  <td>
                    {s.marks_awarded ? (
                      <span style={{ fontWeight: 800, color: '#10b981' }}>{s.marks_awarded}/100</span>
                    ) : (
                      <span style={{ color: 'var(--text-soft)', fontSize: '0.8rem' }}>Pending</span>
                    )}
                  </td>
                  <td>
                    <a 
                      href={s.file_url} 
                      target="_blank" 
                      rel="noopener noreferrer" 
                      className="btn btn-secondary btn-sm"
                    >
                      <Download size={14} /> Download
                    </a>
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
