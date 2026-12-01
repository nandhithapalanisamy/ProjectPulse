import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { ProgressBar } from '../components/ProgressBar';
import { Modal } from '../components/Modal';
import { useAuth } from '../context/AuthContext';
import { 
  FolderKanban, 
  Users, 
  Calendar, 
  CheckSquare, 
  FileText, 
  Award, 
  GitBranch, 
  TrendingUp, 
  Activity, 
  Printer, 
  CheckCircle2, 
  Clock, 
  ExternalLink, 
  Edit3, 
  ShieldCheck, 
  AlertTriangle, 
  ArrowRight,
  BookOpen,
  Code2,
  Layers,
  HelpCircle
} from 'lucide-react';

export const ProjectDetailsPage = () => {
  const { projectId } = useParams();
  const { user, role } = useAuth();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [team, setTeam] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview'); // 'overview' | 'team' | 'registration_sheet'

  // Edit Modal State
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    title: '',
    description: '',
    domain: '',
    sub_domain: '',
    problem_statement: '',
    proposed_solution: '',
    expected_outcome: '',
    repository_url: '',
    objectives_text: '',
    tech_stack_text: ''
  });

  // Class Advisor acknowledgment state
  const [acknowledging, setAcknowledging] = useState(false);

  useEffect(() => {
    fetchProjectData();
  }, [projectId]);

  const fetchProjectData = async () => {
    try {
      setLoading(true);
      const [projRes, teamRes] = await Promise.all([
        api.get(`/projects/${projectId}`),
        api.get(`/teams/${projectId}`).catch(() => ({ data: { members: [] } }))
      ]);
      setProject(projRes.data);
      setTeam(teamRes.data);

      const p = projRes.data;
      setEditForm({
        title: p.title || '',
        description: p.description || '',
        domain: p.domain || '',
        sub_domain: p.sub_domain || '',
        problem_statement: p.problem_statement || '',
        proposed_solution: p.proposed_solution || '',
        expected_outcome: p.expected_outcome || '',
        repository_url: p.repository_url || '',
        objectives_text: (p.objectives || []).join('\n'),
        tech_stack_text: (p.technology_stack || []).join(', ')
      });
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateProject = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        title: editForm.title,
        description: editForm.description,
        domain: editForm.domain,
        sub_domain: editForm.sub_domain,
        problem_statement: editForm.problem_statement,
        proposed_solution: editForm.proposed_solution,
        expected_outcome: editForm.expected_outcome,
        repository_url: editForm.repository_url,
        objectives: editForm.objectives_text.split('\n').map(s => s.trim()).filter(Boolean),
        technology_stack: editForm.tech_stack_text.split(',').map(s => s.trim()).filter(Boolean)
      };

      await api.put(`/projects/${projectId}`, payload);
      setIsEditModalOpen(false);
      fetchProjectData();
      alert('Project specifications updated successfully!');
    } catch (err) {
      alert('Update failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleClassAdvisorAck = async () => {
    setAcknowledging(true);
    try {
      await api.put(`/projects/${projectId}/acknowledge`);
      fetchProjectData();
      alert('Project verified and acknowledged by Class Advisor!');
    } catch (err) {
      alert('Acknowledgment failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setAcknowledging(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  if (loading) {
    return (
      <div className="page-body" style={{ textAlign: 'center', padding: '60px' }}>
        <p style={{ color: 'var(--text-soft)', fontWeight: 600 }}>Loading Project Details...</p>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="page-body" style={{ textAlign: 'center', padding: '60px' }}>
        <h2>Project Not Found</h2>
        <p style={{ color: 'var(--text-soft)', marginBottom: '20px' }}>
          The requested project code does not exist or you lack authorization to access it.
        </p>
        <button onClick={() => navigate('/projects')} className="btn btn-primary">
          Back to Projects Directory
        </button>
      </div>
    );
  }

  const isAdvisor = role === 'CLASS_ADVISOR' || user?.full_name === project.class_advisor_name;
  const canEdit = ['SUPER_ADMIN', 'HOD', 'DEPARTMENT_ADMIN', 'COORDINATOR', 'PROJECT_GUIDE'].includes(role);

  return (
    <div className="page-body">
      {/* Page Header */}
      <div className="page-header" style={{ marginBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
            <span style={{ fontWeight: 800, color: 'var(--primary)', fontSize: '0.95rem' }}>{project.project_id}</span>
            <span style={{ color: 'var(--border-dark)' }}>•</span>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-soft)' }}>{project.department}</span>
            <span style={{ color: 'var(--border-dark)' }}>•</span>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-soft)' }}>Academic Year {project.academic_year} (Sem {project.semester})</span>
          </div>
          <h1 className="page-title" style={{ fontSize: '1.6rem', marginBottom: '4px' }}>{project.title}</h1>
          <p className="page-subtitle" style={{ fontSize: '0.9rem' }}>
            {project.domain} {project.sub_domain ? `• ${project.sub_domain}` : ''}
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          {canEdit && (
            <button onClick={() => setIsEditModalOpen(true)} className="btn btn-secondary btn-sm">
              <Edit3 size={14} /> Edit Specifications
            </button>
          )}

          <button onClick={handlePrint} className="btn btn-secondary btn-sm" title="Print Digital Registration Sheet">
            <Printer size={14} /> Print Sheet
          </button>
        </div>
      </div>

      {/* Status & Risk Badges Banner */}
      <div className="card" style={{ padding: '16px 20px', marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-soft)', marginBottom: '3px' }}>
              OFFICIAL ACADEMIC STATUS
            </div>
            <StatusBadge status={project.status} />
          </div>

          <div style={{ borderLeft: '1px solid #e2e8f0', paddingLeft: '16px' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-soft)', marginBottom: '3px' }}>
              CURRENT DEFENSE STAGE
            </div>
            <span className="badge badge-blue" style={{ fontWeight: 700 }}>
              {project.current_stage || 'Review 0'}
            </span>
          </div>

          <div style={{ borderLeft: '1px solid #e2e8f0', paddingLeft: '16px' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-soft)', marginBottom: '3px' }}>
              CALCULATED AI RISK
            </div>
            <span className={`badge ${
              project.health_category === 'AT RISK' ? 'badge-risk' :
              project.health_category === 'NEEDS ATTENTION' ? 'badge-attention' : 'badge-healthy'
            }`}>
              {project.health_category || 'HEALTHY'} ({project.health_score || 85}/100)
            </span>
          </div>
        </div>

        {/* Advisor Ack Status */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {project.class_advisor_acknowledged ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0', padding: '6px 12px', borderRadius: '6px', fontSize: '0.82rem', color: '#065f46', fontWeight: 700 }}>
              <CheckCircle2 size={15} color="#10b981" /> Class Advisor Acknowledged
            </div>
          ) : isAdvisor ? (
            <button 
              onClick={handleClassAdvisorAck} 
              disabled={acknowledging}
              className="btn btn-primary btn-sm"
            >
              <CheckCircle2 size={14} /> Acknowledge Project as Class Advisor
            </button>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#fffbeb', border: '1px solid #fde68a', padding: '6px 12px', borderRadius: '6px', fontSize: '0.82rem', color: '#92400e', fontWeight: 600 }}>
              <Clock size={14} /> Awaiting Advisor Acknowledgment
            </div>
          )}
        </div>
      </div>

      {/* MODULE QUICK LAUNCH HUB */}
      <div style={{ marginBottom: '24px' }}>
        <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '10px' }}>
          Project Lifecycle Functional Modules
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '12px' }}>
          <Link to={`/tasks?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', transition: 'transform 0.2s, box-shadow 0.2s', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <CheckSquare size={20} color="#2563eb" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Tasks Board</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Assignee velocities</div>
          </Link>

          <Link to={`/milestones?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Calendar size={20} color="#10b981" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Milestones</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Deliverable deadlines</div>
          </Link>

          <Link to={`/reviews?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Award size={20} color="#8b5cf6" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Reviews & Defense</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Rubrics & marks</div>
          </Link>

          <Link to={`/submissions?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <FileText size={20} color="#f59e0b" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Submissions</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Reports & code files</div>
          </Link>

          <Link to={`/github?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <GitBranch size={20} color="#0f172a" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>GitHub Tracking</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Commits & PR audit</div>
          </Link>

          <Link to={`/health?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Activity size={20} color="#ef4444" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>AI Project Health</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Algorithmic pacing</div>
          </Link>

          <Link to={`/contributions?project_id=${project.project_id}`} className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Users size={20} color="#06b6d4" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Contributions</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Workload balance</div>
          </Link>

          <Link to="/reports" className="card" style={{ padding: '14px', textDecoration: 'none', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <TrendingUp size={20} color="#16a34a" />
              <ArrowRight size={14} color="#94a3b8" />
            </div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-main)', marginTop: '4px' }}>Academic Reports</div>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>Department analytics</div>
          </Link>
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs" style={{ marginBottom: '20px' }}>
        <button 
          onClick={() => setActiveTab('overview')} 
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
        >
          <BookOpen size={16} /> Project Overview & Deadlines
        </button>

        <button 
          onClick={() => setActiveTab('team')} 
          className={`tab-btn ${activeTab === 'team' ? 'active' : ''}`}
        >
          <Users size={16} /> Team & Supervision Roster
        </button>

        <button 
          onClick={() => setActiveTab('registration_sheet')} 
          className={`tab-btn ${activeTab === 'registration_sheet' ? 'active' : ''}`}
        >
          <FileText size={16} /> Digital Project Registration Sheet
        </button>
      </div>

      {/* TAB 1: OVERVIEW & DEADLINES */}
      {activeTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Progress & Deadlines Card */}
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '14px' }}>
              Milestone Progress & Academic Timeline
            </h3>

            <div style={{ marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '6px' }}>
                <span style={{ fontWeight: 600 }}>Overall Completion</span>
                <span style={{ fontWeight: 800 }}>{project.completion_percentage || 0}%</span>
              </div>
              <ProgressBar percentage={project.completion_percentage || 0} />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', paddingTop: '12px', borderTop: '1px solid #f1f5f9' }}>
              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase', fontWeight: 600 }}>
                  Project Start Date
                </div>
                <div style={{ fontWeight: 700, fontSize: '0.95rem', marginTop: '2px' }}>
                  {project.start_date || 'August 2025'}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase', fontWeight: 600 }}>
                  Expected Defense Date
                </div>
                <div style={{ fontWeight: 700, fontSize: '0.95rem', marginTop: '2px', color: '#2563eb' }}>
                  {project.expected_completion_date || 'May 2026'}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase', fontWeight: 600 }}>
                  Repository Remote
                </div>
                <div style={{ marginTop: '2px' }}>
                  {project.repository_url ? (
                    <a href={project.repository_url} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--primary)', fontWeight: 600, fontSize: '0.85rem', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                      GitHub Remote <ExternalLink size={13} />
                    </a>
                  ) : (
                    <span style={{ color: '#94a3b8', fontSize: '0.85rem' }}>Not linked</span>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Scope and Details */}
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '14px' }}>
              Academic Scope & Specifications
            </h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {project.problem_statement && (
                <div>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '4px' }}>
                    Problem Statement
                  </div>
                  <div style={{ fontSize: '0.88rem', color: 'var(--text-main)', lineHeight: 1.6 }}>
                    {project.problem_statement}
                  </div>
                </div>
              )}

              {project.proposed_solution && (
                <div>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '4px' }}>
                    Proposed Methodology & Architecture
                  </div>
                  <div style={{ fontSize: '0.88rem', color: 'var(--text-main)', lineHeight: 1.6 }}>
                    {project.proposed_solution}
                  </div>
                </div>
              )}

              {project.objectives && project.objectives.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '6px' }}>
                    Numbered Objectives
                  </div>
                  <ul style={{ paddingLeft: '20px', margin: 0, fontSize: '0.88rem', lineHeight: 1.6 }}>
                    {project.objectives.map((obj, i) => (
                      <li key={i}>{obj}</li>
                    ))}
                  </ul>
                </div>
              )}

              {project.technology_stack && project.technology_stack.length > 0 && (
                <div>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '6px' }}>
                    Technology Stack
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                    {project.technology_stack.map((tech, i) => (
                      <span key={i} className="badge badge-gray" style={{ fontSize: '0.8rem', padding: '4px 10px' }}>
                        {tech}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: TEAM & SUPERVISION ROSTER */}
      {activeTab === 'team' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Faculty Supervision Grid */}
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '14px' }}>
              Faculty Supervision & Evaluation Committee
            </h3>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px' }}>
              <div style={{ padding: '14px', borderRadius: '8px', border: '1px solid #e2e8f0', backgroundColor: '#f8fafc' }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#2563eb', textTransform: 'uppercase' }}>
                  Project Guide
                </div>
                <div style={{ fontWeight: 800, fontSize: '1rem', marginTop: '4px', color: 'var(--text-main)' }}>
                  {project.guide_name || 'Unassigned'}
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                  Primary Technical Mentor
                </div>
              </div>

              <div style={{ padding: '14px', borderRadius: '8px', border: '1px solid #e2e8f0', backgroundColor: '#f8fafc' }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#10b981', textTransform: 'uppercase' }}>
                  Project Coordinator
                </div>
                <div style={{ fontWeight: 800, fontSize: '1rem', marginTop: '4px', color: 'var(--text-main)' }}>
                  {project.coordinator_name || 'Unassigned Coordinator'}
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                  Department Capstone Coordinator
                </div>
              </div>

              <div style={{ padding: '14px', borderRadius: '8px', border: '1px solid #e2e8f0', backgroundColor: '#f8fafc' }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#8b5cf6', textTransform: 'uppercase' }}>
                  Head of Department
                </div>
                <div style={{ fontWeight: 800, fontSize: '1rem', marginTop: '4px', color: 'var(--text-main)' }}>
                  {project.hod_name || 'Unassigned HOD'}
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                  HOD, Computer Science & Eng.
                </div>
              </div>

              <div style={{ padding: '14px', borderRadius: '8px', border: '1px solid #e2e8f0', backgroundColor: '#f8fafc' }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#f59e0b', textTransform: 'uppercase' }}>
                  Class Advisor
                </div>
                <div style={{ fontWeight: 800, fontSize: '1rem', marginTop: '4px', color: 'var(--text-main)' }}>
                  {project.class_advisor_name || 'Unassigned Advisor'}
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                  Section IV-A Academic Advisor
                </div>
              </div>
            </div>
          </div>

          {/* Student Team Roster */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Enrolled Student Team Members</h3>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                  Official cohort registration for this capstone project
                </p>
              </div>
            </div>

            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Student Name</th>
                    <th>Team Role</th>
                    <th>Roll Number</th>
                    <th>Email Address</th>
                  </tr>
                </thead>
                <tbody>
                  {team?.members?.map((m, i) => (
                    <tr key={m.student_id || i}>
                      <td>
                        <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{m.student_name}</div>
                      </td>
                      <td>
                        <span className={`badge ${m.role === 'Team Leader' ? 'badge-blue' : 'badge-gray'}`} style={{ fontWeight: 700 }}>
                          {m.role || 'Member'}
                        </span>
                      </td>
                      <td>{m.roll_number || '—'}</td>
                      <td>{m.email}</td>
                    </tr>
                  ))}
                  {(!team?.members || team.members.length === 0) && (
                    <tr>
                      <td colSpan="4" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                        No students enrolled in this project team.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: DIGITAL REGISTRATION SHEET (PRINTABLE) */}
      {activeTab === 'registration_sheet' && (
        <div className="card" style={{ padding: '32px', backgroundColor: '#ffffff', border: '1px solid #cbd5e1' }}>
          {/* Institutional Header */}
          <div style={{ textAlign: 'center', borderBottom: '2px solid #0f172a', paddingBottom: '16px', marginBottom: '24px' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.5px', margin: 0 }}>
              Department of {project.department}
            </h2>
            <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#475569', marginTop: '4px' }}>
              Final Year Capstone Project — Digital Registration & Scope Endorsement Sheet
            </div>
            <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '2px' }}>
              Academic Year: {project.academic_year} • Semester: {project.semester} • Section: {project.section || 'A'}
            </div>
          </div>

          {/* Project Details Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '20px', fontSize: '0.85rem' }}>
            <div>
              <div style={{ color: '#64748b', fontWeight: 600 }}>Project ID:</div>
              <div style={{ fontWeight: 800, fontSize: '0.95rem' }}>{project.project_id}</div>
            </div>

            <div>
              <div style={{ color: '#64748b', fontWeight: 600 }}>Domain / Track:</div>
              <div style={{ fontWeight: 700 }}>{project.domain} ({project.sub_domain || 'General'})</div>
            </div>

            <div style={{ gridColumn: 'span 2' }}>
              <div style={{ color: '#64748b', fontWeight: 600 }}>Project Title:</div>
              <div style={{ fontWeight: 800, fontSize: '1.05rem', color: '#0f172a' }}>{project.title}</div>
            </div>

            <div style={{ gridColumn: 'span 2' }}>
              <div style={{ color: '#64748b', fontWeight: 600, marginBottom: '2px' }}>Problem Statement:</div>
              <div style={{ lineHeight: 1.5, color: '#334155' }}>{project.problem_statement || project.description}</div>
            </div>

            <div style={{ gridColumn: 'span 2' }}>
              <div style={{ color: '#64748b', fontWeight: 600, marginBottom: '2px' }}>Proposed Solution:</div>
              <div style={{ lineHeight: 1.5, color: '#334155' }}>{project.proposed_solution || 'Full architectural design specification'}</div>
            </div>
          </div>

          {/* Team Composition Table */}
          <div style={{ marginBottom: '24px' }}>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', marginBottom: '8px', color: '#0f172a' }}>
              Team Member Endorsement Roster:
            </div>
            <table className="table" style={{ border: '1px solid #e2e8f0', fontSize: '0.82rem' }}>
              <thead>
                <tr style={{ backgroundColor: '#f8fafc' }}>
                  <th>Roll Number</th>
                  <th>Student Name</th>
                  <th>Designated Role</th>
                  <th>Institutional Email</th>
                </tr>
              </thead>
              <tbody>
                {team?.members?.map((m, idx) => (
                  <tr key={idx}>
                    <td><strong>{m.roll_number || '—'}</strong></td>
                    <td>{m.student_name}</td>
                    <td>{m.role || 'Member'}</td>
                    <td>{m.email}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Four-Party Approvals Matrix */}
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', marginBottom: '10px', color: '#0f172a' }}>
              Department Governance & Committee Approvals:
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', textAlign: 'center', fontSize: '0.78rem' }}>
              <div style={{ border: '1px solid #cbd5e1', borderRadius: '6px', padding: '12px', backgroundColor: '#f8fafc' }}>
                <div style={{ fontWeight: 700, color: '#0f172a' }}>Project Guide</div>
                <div style={{ fontWeight: 600, marginTop: '4px' }}>{project.guide_name || 'Supervising Faculty'}</div>
                <div style={{ marginTop: '12px', color: '#16a34a', fontWeight: 700 }}>
                  ✓ {project.review_0_approved ? 'APPROVED' : 'EVALUATED'}
                </div>
              </div>

              <div style={{ border: '1px solid #cbd5e1', borderRadius: '6px', padding: '12px', backgroundColor: '#f8fafc' }}>
                <div style={{ fontWeight: 700, color: '#0f172a' }}>Coordinator</div>
                <div style={{ fontWeight: 600, marginTop: '4px' }}>{project.coordinator_name || 'Unassigned Coordinator'}</div>
                <div style={{ marginTop: '12px', color: '#16a34a', fontWeight: 700 }}>
                  ✓ VALIDATED
                </div>
              </div>

              <div style={{ border: '1px solid #cbd5e1', borderRadius: '6px', padding: '12px', backgroundColor: '#f8fafc' }}>
                <div style={{ fontWeight: 700, color: '#0f172a' }}>Class Advisor</div>
                <div style={{ fontWeight: 600, marginTop: '4px' }}>{project.class_advisor_name || 'Unassigned Advisor'}</div>
                <div style={{ marginTop: '12px', color: project.class_advisor_acknowledged ? '#16a34a' : '#d97706', fontWeight: 700 }}>
                  {project.class_advisor_acknowledged ? '✓ ACKNOWLEDGED' : 'PENDING'}
                </div>
              </div>

              <div style={{ border: '1px solid #cbd5e1', borderRadius: '6px', padding: '12px', backgroundColor: '#f8fafc' }}>
                <div style={{ fontWeight: 700, color: '#0f172a' }}>HOD</div>
                <div style={{ fontWeight: 600, marginTop: '4px' }}>{project.hod_name || 'Unassigned HOD'}</div>
                <div style={{ marginTop: '12px', color: '#16a34a', fontWeight: 700 }}>
                  ✓ ENDORSED
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* EDIT MODAL */}
      <Modal isOpen={isEditModalOpen} onClose={() => setIsEditModalOpen(false)} title="Edit Project Specifications" maxWidth="600px">
        <form onSubmit={handleUpdateProject} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Project Title *
            </label>
            <input 
              type="text" 
              required
              className="form-input" 
              value={editForm.title}
              onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Domain *
              </label>
              <input 
                type="text" 
                required
                className="form-input" 
                value={editForm.domain}
                onChange={(e) => setEditForm({ ...editForm, domain: e.target.value })}
              />
            </div>

            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Sub-Domain
              </label>
              <input 
                type="text" 
                className="form-input" 
                value={editForm.sub_domain}
                onChange={(e) => setEditForm({ ...editForm, sub_domain: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Problem Statement
            </label>
            <textarea 
              rows="3"
              className="form-input" 
              value={editForm.problem_statement}
              onChange={(e) => setEditForm({ ...editForm, problem_statement: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Proposed Methodology / Solution
            </label>
            <textarea 
              rows="3"
              className="form-input" 
              value={editForm.proposed_solution}
              onChange={(e) => setEditForm({ ...editForm, proposed_solution: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Numbered Objectives (one per line)
            </label>
            <textarea 
              rows="3"
              className="form-input" 
              value={editForm.objectives_text}
              onChange={(e) => setEditForm({ ...editForm, objectives_text: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Technology Stack (comma separated)
            </label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. React, FastAPI, PyTorch, MongoDB"
              value={editForm.tech_stack_text}
              onChange={(e) => setEditForm({ ...editForm, tech_stack_text: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              GitHub Repository Remote URL
            </label>
            <input 
              type="url" 
              className="form-input" 
              placeholder="https://github.com/organization/repo"
              value={editForm.repository_url}
              onChange={(e) => setEditForm({ ...editForm, repository_url: e.target.value })}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '10px' }}>
            <button type="button" onClick={() => setIsEditModalOpen(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm">
              Save Specifications
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
