import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { FolderPlus, ArrowLeft } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const NewProjectPage = () => {
  const navigate = useNavigate();
  const { user, role } = useAuth();

  const [formData, setFormData] = useState({
    title: '',
    description: '',
    domain: 'Artificial Intelligence & Machine Learning',
    academic_year: '2025-2026',
    semester: 8,
    project_type: 'Final Year Capstone',
    repository_url: '',
    start_date: '2026-01-15',
    expected_completion_date: '2026-05-15',
    guide_id: '',
    member_ids: []
  });

  const [guides, setGuides] = useState([]);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDropdownData = async () => {
      try {
        const [gRes, sRes] = await Promise.all([
          api.get('/users/?role=PROJECT_GUIDE'),
          api.get('/users/?role=STUDENT')
        ]);
        setGuides(gRes.data);
        setStudents(sRes.data);
        if (gRes.data.length > 0) {
          setFormData((prev) => ({ ...prev, guide_id: gRes.data[0].id }));
        }
      } catch (err) {
        console.error(err);
      }
    };
    fetchDropdownData();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/projects/', formData);
      navigate(`/projects/${res.data.project_id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to register project');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-body" style={{ maxWidth: '800px' }}>
      <button 
        onClick={() => navigate(-1)} 
        className="btn btn-secondary btn-sm"
        style={{ marginBottom: '16px' }}
      >
        <ArrowLeft size={14} /> Back
      </button>

      <div className="card">
        <div className="card-header">
          <div>
            <h1 className="page-title" style={{ fontSize: '1.4rem' }}>Register New Academic Project</h1>
            <p className="page-subtitle">Initiate student project lifecycle, team roster, and faculty guide allocation.</p>
          </div>
        </div>

        {error && (
          <div style={{ padding: '12px', backgroundColor: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', color: '#991b1b', marginBottom: '16px' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Project Title</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Real-Time Autonomous Edge AI Obstacle Detection System"
              value={formData.title} 
              onChange={(e) => setFormData({ ...formData, title: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Problem Abstract / Description</label>
            <textarea 
              className="form-textarea" 
              rows="4" 
              placeholder="Detailed description of project problem statement, novelty, and methodology..."
              value={formData.description} 
              onChange={(e) => setFormData({ ...formData, description: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div className="form-group">
              <label className="form-label">Technical Domain</label>
              <select 
                className="form-select" 
                value={formData.domain} 
                onChange={(e) => setFormData({ ...formData, domain: e.target.value })}
              >
                <option value="Artificial Intelligence & Machine Learning">AI & Machine Learning</option>
                <option value="Cybersecurity & Blockchain">Cybersecurity & Blockchain</option>
                <option value="Cloud Computing & Distributed Systems">Cloud Computing</option>
                <option value="Internet of Things & Embedded Systems">IoT & Embedded Systems</option>
                <option value="Computer Vision & Robotics">Computer Vision & Robotics</option>
                <option value="Data Science & Big Data Analytics">Data Science & Analytics</option>
                <option value="Full-Stack Web & Mobile Architectures">Web & Mobile Architectures</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Assigned Faculty Guide</label>
              <select 
                className="form-select" 
                value={formData.guide_id} 
                onChange={(e) => setFormData({ ...formData, guide_id: e.target.value })}
              >
                <option value="">Select Faculty Guide</option>
                {guides.map((g) => (
                  <option key={g.id} value={g.id}>{g.full_name} ({g.designation || 'Guide'})</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <div className="form-group">
              <label className="form-label">Academic Year</label>
              <input 
                type="text" 
                className="form-input" 
                value={formData.academic_year} 
                onChange={(e) => setFormData({ ...formData, academic_year: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Semester</label>
              <select 
                className="form-select" 
                value={formData.semester} 
                onChange={(e) => setFormData({ ...formData, semester: parseInt(e.target.value) })}
              >
                <option value={7}>Semester 7 (Phase 1)</option>
                <option value={8}>Semester 8 (Phase 2 Capstone)</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Project Type</label>
              <select 
                className="form-select" 
                value={formData.project_type} 
                onChange={(e) => setFormData({ ...formData, project_type: e.target.value })}
              >
                <option value="Final Year Capstone">Final Year Capstone</option>
                <option value="Mini Project">Mini Project</option>
                <option value="Research Project">Research Project</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div className="form-group">
              <label className="form-label">Start Date</label>
              <input 
                type="date" 
                className="form-input" 
                value={formData.start_date} 
                onChange={(e) => setFormData({ ...formData, start_date: e.target.value })} 
                required 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Expected Completion Date</label>
              <input 
                type="date" 
                className="form-input" 
                value={formData.expected_completion_date} 
                onChange={(e) => setFormData({ ...formData, expected_completion_date: e.target.value })} 
                required 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">GitHub Repository URL (Optional)</label>
            <input 
              type="url" 
              className="form-input" 
              placeholder="https://github.com/organization/repo-name"
              value={formData.repository_url} 
              onChange={(e) => setFormData({ ...formData, repository_url: e.target.value })} 
            />
          </div>

          <button 
            type="submit" 
            className="btn btn-primary" 
            style={{ width: '100%', padding: '12px', marginTop: '12px' }}
            disabled={loading}
          >
            {loading ? 'Registering Project...' : 'Register Project & Initialize 6 Academic Milestones'}
          </button>
        </form>
      </div>
    </div>
  );
};
