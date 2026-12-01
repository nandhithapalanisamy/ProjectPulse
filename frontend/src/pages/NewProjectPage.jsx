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
    sub_domain: 'Deep Learning & Edge Computing',
    department: user?.department || 'Computer Science & Engineering',
    department_code: user?.department_code || 'CSE',
    academic_year: '2025-2026',
    semester: 8,
    year: 'IV',
    section: 'A',
    project_type: 'Final Year Capstone',
    team_name: '',
    problem_statement: '',
    proposed_solution: '',
    objectives: '1. Formulate problem statement and requirements\n2. Design system architecture and database schema\n3. Implement core neural models and web dashboard\n4. Execute verification tests and deploy prototype',
    technology_stack: 'Python, PyTorch, FastAPI, React, MongoDB, Docker',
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
        const deptKey = user?.department_code || user?.department || 'CSE';
        const [gRes, sRes] = await Promise.all([
          api.get(`/departments/${encodeURIComponent(deptKey)}/guides`).catch(() => api.get('/users/?role=PROJECT_GUIDE')),
          api.get('/users/?role=STUDENT')
        ]);
        const guideList = gRes.data || [];
        setGuides(guideList);
        setStudents((sRes.data || []).filter(s => s.id !== user?.id));
        const firstAvail = guideList.find(g => g.is_available !== false);
        if (firstAvail) {
          setFormData((prev) => ({ ...prev, guide_id: firstAvail.id }));
        }
      } catch (err) {
        console.error(err);
      }
    };
    fetchDropdownData();
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const selectedGuide = guides.find(g => g.id === formData.guide_id);
    if (selectedGuide && selectedGuide.is_available === false) {
      setError(`Selected guide ${selectedGuide.full_name} is FULL (No available project slots). Please choose an available guide.`);
      return;
    }

    setLoading(true);
    try {
      const payload = {
        ...formData,
        objectives: formData.objectives.split('\n').map(s => s.trim()).filter(Boolean),
        technology_stack: formData.technology_stack.split(',').map(s => s.trim()).filter(Boolean),
        department: user?.department || formData.department,
        department_code: user?.department_code || formData.department_code
      };
      const res = await api.post('/projects/', payload);
      navigate(`/projects/${res.data.project_id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit Review 0 project proposal');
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
          {/* Project Title */}
          <div className="form-group">
            <label className="form-label" style={{ fontWeight: 700 }}>Project Title (Review 0 Selection) *</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Vision Transformer & Federated Learning for Multi-Hospital Mammography Diagnosis"
              value={formData.title} 
              onChange={(e) => setFormData({ ...formData, title: e.target.value })} 
              required 
            />
          </div>

          {/* Team Name */}
          <div className="form-group">
            <label className="form-label">Team Name *</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. MedVision NeuroLabs"
              value={formData.team_name} 
              onChange={(e) => setFormData({ ...formData, team_name: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div className="form-group">
              <label className="form-label">Technical Domain *</label>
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
              <label className="form-label">Sub-Domain / Specialization Area</label>
              <input 
                type="text" 
                className="form-input" 
                placeholder="e.g. Federated Learning & Vision Transformers"
                value={formData.sub_domain} 
                onChange={(e) => setFormData({ ...formData, sub_domain: e.target.value })} 
              />
            </div>
          </div>

          {/* Guide Selection with Live Capacity */}
          <div className="form-group" style={{ padding: '14px', backgroundColor: '#f8fafc', border: '1px solid #cbd5e1', borderRadius: '10px' }}>
            <label className="form-label" style={{ fontWeight: 700, color: '#1e293b' }}>
              Preferred Project Guide / Faculty Mentor (Enforced Capacity) *
            </label>
            <p style={{ fontSize: '0.78rem', color: '#64748b', marginBottom: '8px' }}>
              Faculty guides are filtered by your department ({user?.department_code || 'CSE'}). Guides with zero available slots cannot be assigned.
            </p>
            <select 
              className="form-select" 
              value={formData.guide_id} 
              onChange={(e) => setFormData({ ...formData, guide_id: e.target.value })}
              required
            >
              <option value="">-- Choose Department Guide --</option>
              {guides.map((g) => {
                const isFull = g.is_available === false || g.available_slots === 0;
                return (
                  <option 
                    key={g.id} 
                    value={g.id}
                    disabled={isFull}
                    style={{ color: isFull ? '#94a3b8' : '#0f172a' }}
                  >
                    {g.full_name} ({g.specialization || g.designation || 'Guide'}) — {isFull ? 'FULL – No available project slots' : `${g.current_projects || 0}/${g.max_capacity || 6} filled (${g.available_slots || 0} slots available)`}
                  </option>
                );
              })}
            </select>
          </div>

          {/* Problem Statement & Description */}
          <div className="form-group">
            <label className="form-label" style={{ fontWeight: 600 }}>Problem Statement *</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              placeholder="State the core academic / industrial problem your project addresses..."
              value={formData.problem_statement} 
              onChange={(e) => setFormData({ ...formData, problem_statement: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label" style={{ fontWeight: 600 }}>Proposed Solution & Novelty *</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              placeholder="Describe your technical methodology, algorithmic novelty, and architecture..."
              value={formData.proposed_solution} 
              onChange={(e) => setFormData({ ...formData, proposed_solution: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Project Objectives (One per line)</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              value={formData.objectives} 
              onChange={(e) => setFormData({ ...formData, objectives: e.target.value })} 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Proposed Technology Stack (Comma-separated)</label>
            <input 
              type="text" 
              className="form-input" 
              value={formData.technology_stack} 
              onChange={(e) => setFormData({ ...formData, technology_stack: e.target.value })} 
            />
          </div>

          {/* Teammates Selection */}
          {students.length > 0 && (
            <div className="form-group">
              <label className="form-label">Select Team Members (Hold Ctrl/Cmd to select multiple)</label>
              <select 
                multiple 
                className="form-select" 
                style={{ height: '100px' }}
                value={formData.member_ids}
                onChange={(e) => {
                  const selected = Array.from(e.target.selectedOptions, opt => opt.value);
                  setFormData({ ...formData, member_ids: selected });
                }}
              >
                {students.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.full_name} ({s.roll_number || s.email})
                  </option>
                ))}
              </select>
            </div>
          )}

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
            style={{ width: '100%', padding: '13px', marginTop: '12px', fontWeight: 700 }}
            disabled={loading}
          >
            {loading ? 'Submitting Review 0 Proposal...' : 'Submit Review 0 (Project Proposal & Title Defense)'}
          </button>
        </form>
      </div>
    </div>
  );
};
