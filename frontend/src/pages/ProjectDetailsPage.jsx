import React, { useState, useEffect } from 'react';
import { useParams, useSearchParams, useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { ProgressBar } from '../components/ProgressBar';
import { HealthScoreCard } from '../components/HealthScoreCard';
import { ContributionCard } from '../components/ContributionCard';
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
  Upload, 
  Plus, 
  RefreshCw, 
  Trash2, 
  CheckCircle,
  Clock,
  ExternalLink,
  MessageSquare
} from 'lucide-react';

export const ProjectDetailsPage = () => {
  const { projectId } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = searchParams.get('tab') || 'overview';

  const { user, role } = useAuth();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [team, setTeam] = useState(null);
  const [milestones, setMilestones] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [submissions, setSubmissions] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [gitActivity, setGitActivity] = useState(null);
  const [healthScore, setHealthScore] = useState(null);
  const [contribution, setContribution] = useState(null);
  const [loading, setLoading] = useState(true);

  // Modals state
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [isSubmitModalOpen, setIsSubmitModalOpen] = useState(false);
  const [isReviewModalOpen, setIsReviewModalOpen] = useState(false);
  const [isGradeModalOpen, setIsGradeModalOpen] = useState(false);
  const [isAddMemberModalOpen, setIsAddMemberModalOpen] = useState(false);

  // Form states
  const [newTask, setNewTask] = useState({ title: '', description: '', milestone_id: '', assigned_student_id: '', priority: 'MEDIUM', due_date: '' });
  const [newSubmission, setNewSubmission] = useState({ milestone_id: '', title: '', notes: '', file: null });
  const [gradeSub, setGradeSub] = useState({ subId: '', status: 'Approved', feedback: '', marks: 90 });
  const [newReview, setNewReview] = useState({ review_type: 'Review 1', title: '', scheduled_date: '', venue: 'Seminar Hall 2' });
  const [newMember, setNewMember] = useState({ student_id: '', role: 'Developer' });
  const [studentsList, setStudentsList] = useState([]);
  const [syncingGit, setSyncingGit] = useState(false);

  const isFacultyOrAdmin = ['PROJECT_GUIDE', 'COORDINATOR', 'DEPARTMENT_ADMIN'].includes(role);

  useEffect(() => {
    fetchAllProjectData();
  }, [projectId]);

  const fetchAllProjectData = async () => {
    try {
      setLoading(true);
      const [pRes, tRes, mRes, tkRes, sRes, rRes, gRes, hRes, cRes] = await Promise.all([
        api.get(`/projects/${projectId}`),
        api.get(`/teams/${projectId}`).catch(() => ({ data: null })),
        api.get(`/milestones/project/${projectId}`).catch(() => ({ data: [] })),
        api.get(`/tasks/project/${projectId}`).catch(() => ({ data: [] })),
        api.get(`/submissions/project/${projectId}`).catch(() => ({ data: [] })),
        api.get(`/reviews/project/${projectId}`).catch(() => ({ data: [] })),
        api.get(`/git/project/${projectId}`).catch(() => ({ data: null })),
        api.get(`/health/project/${projectId}`).catch(() => ({ data: null })),
        api.get(`/contributions/project/${projectId}`).catch(() => ({ data: null })),
      ]);

      setProject(pRes.data);
      setTeam(tRes.data);
      setMilestones(mRes.data);
      setTasks(tkRes.data);
      setSubmissions(sRes.data);
      setReviews(rRes.data);
      setGitActivity(gRes.data);
      setHealthScore(hRes.data);
      setContribution(cRes.data);

      // Also fetch students for adding team member
      const studs = await api.get('/users/?role=STUDENT').catch(() => ({ data: [] }));
      setStudentsList(studs.data);
    } catch (err) {
      console.error("Failed to load project details:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleTabChange = (tabName) => {
    setSearchParams({ tab: tabName });
  };

  // Task Handlers
  const handleCreateTask = async (e) => {
    e.preventDefault();
    try {
      await api.post('/tasks/', { ...newTask, project_id: projectId });
      setIsTaskModalOpen(false);
      setNewTask({ title: '', description: '', milestone_id: '', assigned_student_id: '', priority: 'MEDIUM', due_date: '' });
      fetchAllProjectData();
    } catch (err) {
      alert("Failed to create task: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleToggleTaskStatus = async (task) => {
    const nextStatus = task.status === 'COMPLETED' ? 'TODO' : 'COMPLETED';
    try {
      await api.put(`/tasks/${task.id}`, { status: nextStatus });
      fetchAllProjectData();
    } catch (err) {
      console.error("Task update failed", err);
    }
  };

  // Submission Upload Handler
  const handleUploadSubmission = async (e) => {
    e.preventDefault();
    if (!newSubmission.file) {
      alert("Please select a file to upload");
      return;
    }
    const formData = new FormData();
    formData.append('project_id', projectId);
    formData.append('milestone_id', newSubmission.milestone_id);
    formData.append('title', newSubmission.title);
    formData.append('notes', newSubmission.notes || '');
    formData.append('file', newSubmission.file);

    try {
      await api.post('/submissions/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setIsSubmitModalOpen(false);
      setNewSubmission({ milestone_id: '', title: '', notes: '', file: null });
      fetchAllProjectData();
    } catch (err) {
      alert("Upload failed: " + (err.response?.data?.detail || err.message));
    }
  };

  // Submission Review/Grade Handler
  const handleGradeSubmission = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/submissions/${gradeSub.subId}/review`, {
        status: gradeSub.status,
        faculty_feedback: gradeSub.feedback,
        marks_awarded: parseFloat(gradeSub.marks)
      });
      setIsGradeModalOpen(false);
      fetchAllProjectData();
    } catch (err) {
      alert("Grading failed: " + (err.response?.data?.detail || err.message));
    }
  };

  // Review Scheduling Handler
  const handleScheduleReview = async (e) => {
    e.preventDefault();
    try {
      await api.post('/reviews/', { ...newReview, project_id: projectId });
      setIsReviewModalOpen(false);
      fetchAllProjectData();
    } catch (err) {
      alert("Review scheduling failed: " + (err.response?.data?.detail || err.message));
    }
  };

  // Team Member Add Handler
  const handleAddMember = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/teams/${projectId}/members`, newMember);
      setIsAddMemberModalOpen(false);
      fetchAllProjectData();
    } catch (err) {
      alert("Add member failed: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleRemoveMember = async (studentId) => {
    if (!confirm("Are you sure you want to remove this member from the project team?")) return;
    try {
      await api.delete(`/teams/${projectId}/members/${studentId}`);
      fetchAllProjectData();
    } catch (err) {
      alert("Remove member failed: " + (err.response?.data?.detail || err.message));
    }
  };

  // GitHub Sync
  const handleSyncGitHub = async () => {
    setSyncingGit(true);
    try {
      await api.post(`/git/project/${projectId}/sync`);
      const gRes = await api.get(`/git/project/${projectId}`);
      setGitActivity(gRes.data);
      // Recalculate health
      const hRes = await api.get(`/health/project/${projectId}`);
      setHealthScore(hRes.data);
    } catch (err) {
      alert("Git sync notice: " + (err.response?.data?.detail || err.message));
    } finally {
      setSyncingGit(false);
    }
  };

  if (loading) {
    return (
      <div className="page-body">
        <p style={{ color: 'var(--text-soft)' }}>Loading project workspace...</p>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="page-body">
        <div className="card" style={{ textAlign: 'center', padding: '40px' }}>
          <h2>Project Not Found</h2>
          <button onClick={() => navigate('/projects')} className="btn btn-primary" style={{ marginTop: '16px' }}>
            Back to Registry
          </button>
        </div>
      </div>
    );
  }

  const tabs = [
    { id: 'overview', label: 'Overview', icon: <FolderKanban size={16} /> },
    { id: 'team', label: `Team (${team?.members?.length || 0})`, icon: <Users size={16} /> },
    { id: 'milestones', label: `Milestones (${milestones.length})`, icon: <Calendar size={16} /> },
    { id: 'tasks', label: `Tasks (${tasks.length})`, icon: <CheckSquare size={16} /> },
    { id: 'submissions', label: `Submissions (${submissions.length})`, icon: <FileText size={16} /> },
    { id: 'reviews', label: `Reviews (${reviews.length})`, icon: <Award size={16} /> },
    { id: 'github', label: 'GitHub Telemetry', icon: <GitBranch size={16} /> },
    { id: 'health', label: 'AI Health Score', icon: <TrendingUp size={16} /> },
    { id: 'contribution', label: 'Contribution Analysis', icon: <Activity size={16} /> },
  ];

  return (
    <div className="page-body">
      {/* Top Project Banner */}
      <div className="card" style={{ marginBottom: '24px', backgroundColor: '#ffffff', borderTop: '4px solid #2563eb' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: 800, color: '#2563eb', fontFamily: 'var(--font-mono)' }}>
                {project.project_id}
              </span>
              <StatusBadge status={project.status} />
              <span className="badge badge-gray">{project.academic_year} • Sem {project.semester}</span>
            </div>

            <h1 style={{ fontSize: '1.65rem', fontWeight: 800, color: 'var(--text-main)', marginBottom: '8px', lineHeight: 1.3 }}>
              {project.title}
            </h1>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              <span>Domain: <strong>{project.domain}</strong></span>
              <span>•</span>
              <span>Guide: <strong>{project.guide_name || 'Unassigned'}</strong></span>
              <span>•</span>
              <span>Team: <strong>{team?.name || 'Assigned'} ({team?.members?.length || 0} students)</strong></span>
            </div>
          </div>

          {/* Top Health Score Badge Highlight */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div style={{ 
              padding: '12px 20px', 
              borderRadius: 'var(--radius-lg)', 
              backgroundColor: healthScore?.category === 'HEALTHY' ? '#ecfdf5' : healthScore?.category === 'NEEDS ATTENTION' ? '#fffbeb' : '#fef2f2',
              border: `1px solid ${healthScore?.category === 'HEALTHY' ? '#a7f3d0' : healthScore?.category === 'NEEDS ATTENTION' ? '#fde68a' : '#fecaca'}`,
              textAlign: 'center'
            }}>
              <div style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-soft)' }}>
                PROJECT HEALTH
              </div>
              <div style={{ 
                fontSize: '2rem', 
                fontWeight: 900, 
                lineHeight: 1.1,
                color: healthScore?.category === 'HEALTHY' ? '#10b981' : healthScore?.category === 'NEEDS ATTENTION' ? '#f59e0b' : '#ef4444'
              }}>
                {healthScore?.score ?? 75}
              </div>
              <StatusBadge status={healthScore?.category || 'HEALTHY'} type="health" />
            </div>
          </div>
        </div>

        {/* Visual Progress Timeline Bar */}
        <div style={{ marginTop: '20px', paddingTop: '16px', borderTop: '1px solid var(--border-light)' }}>
          <ProgressBar progress={project.completion_percentage} />
        </div>
      </div>

      {/* Tabs Navigation Bar */}
      <div className="tabs">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => handleTabChange(t.id)}
            className={`tab-btn ${activeTab === t.id ? 'active' : ''}`}
          >
            {t.icon}
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '20px' }}>
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: '14px' }}>Project Abstract & Methodology</h3>
            <p style={{ fontSize: '0.92rem', color: 'var(--text-main)', lineHeight: 1.6 }}>
              {project.description || "No project description provided."}
            </p>

            <div style={{ marginTop: '24px', display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '14px' }}>
              <div style={{ padding: '12px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)' }}>
                <span style={{ fontSize: '0.74rem', color: 'var(--text-soft)', textTransform: 'uppercase', fontWeight: 600 }}>Start Date</span>
                <div style={{ fontSize: '0.92rem', fontWeight: 700 }}>{project.start_date}</div>
              </div>
              <div style={{ padding: '12px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)' }}>
                <span style={{ fontSize: '0.74rem', color: 'var(--text-soft)', textTransform: 'uppercase', fontWeight: 600 }}>Expected Completion</span>
                <div style={{ fontSize: '0.92rem', fontWeight: 700 }}>{project.expected_completion_date}</div>
              </div>
            </div>

            {project.repository_url && (
              <div style={{ marginTop: '16px', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.86rem' }}>
                <GitBranch size={16} color="#2563eb" />
                <span>Repository: </span>
                <a href={project.repository_url} target="_blank" rel="noopener noreferrer" style={{ fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                  {project.repository_url} <ExternalLink size={12} />
                </a>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <HealthScoreCard health={healthScore} />
          </div>
        </div>
      )}

      {/* TAB 2: TEAM */}
      {activeTab === 'team' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Users size={20} color="#2563eb" />
                Team Members & Academic Roles
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Flexible team role structure (Team Leader, Developer, Research, Documentation, Testing)
              </p>
            </div>
            {isFacultyOrAdmin && (
              <button onClick={() => setIsAddMemberModalOpen(true)} className="btn btn-primary btn-sm">
                <Plus size={14} /> Add Student to Team
              </button>
            )}
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Student Name</th>
                  <th>Roll / Registration No.</th>
                  <th>Email Address</th>
                  <th>Assigned Role</th>
                  <th>Joined Date</th>
                  {isFacultyOrAdmin && <th>Action</th>}
                </tr>
              </thead>
              <tbody>
                {(team?.members || []).map((m) => (
                  <tr key={m.student_id}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{m.student_name}</div>
                    </td>
                    <td>{m.roll_number || '22CS0' + m.student_id.slice(-3)}</td>
                    <td>{m.student_email}</td>
                    <td>
                      <span className="badge badge-blue">{m.role}</span>
                    </td>
                    <td>{new Date(m.joined_at).toLocaleDateString()}</td>
                    {isFacultyOrAdmin && (
                      <td>
                        <button 
                          onClick={() => handleRemoveMember(m.student_id)}
                          style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', padding: '4px' }}
                          title="Remove Member"
                        >
                          <Trash2 size={16} />
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: MILESTONES */}
      {activeTab === 'milestones' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Calendar size={20} color="#2563eb" />
                Academic Project Lifecycle Milestones
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Department timeline tracking, deliverable requirements, and faculty review comments.
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {milestones.map((m) => (
              <div key={m.id} style={{ border: '1px solid var(--border-light)', borderRadius: 'var(--radius-md)', padding: '18px', backgroundColor: '#ffffff' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
                  <div>
                    <h4 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-main)' }}>
                      {m.title}
                    </h4>
                    <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                      {m.description}
                    </p>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {m.faculty_score && (
                      <span className="badge badge-healthy">Marks: {m.faculty_score}/100</span>
                    )}
                    <StatusBadge status={m.status} />
                  </div>
                </div>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', fontSize: '0.8rem', color: 'var(--text-soft)', marginBottom: '12px' }}>
                  <span>Target Due Date: <strong>{m.due_date}</strong></span>
                  <span>•</span>
                  <span>Submission Requirement: <strong>{m.submission_requirement}</strong></span>
                  <span>•</span>
                  <span>Submission Status: <strong>{m.submission_status}</strong></span>
                </div>

                <ProgressBar progress={m.completion_percentage} />

                {m.faculty_feedback && (
                  <div style={{ marginTop: '12px', padding: '10px 14px', backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 'var(--radius-sm)', fontSize: '0.84rem', color: '#166534' }}>
                    <strong>Faculty Feedback:</strong> {m.faculty_feedback}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: TASKS */}
      {activeTab === 'tasks' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <CheckSquare size={20} color="#2563eb" />
                Team Task Execution Board
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Track individual responsibilities, deadlines, and milestone linkages.
              </p>
            </div>
            <button onClick={() => setIsTaskModalOpen(true)} className="btn btn-primary btn-sm">
              <Plus size={14} /> Assign New Task
            </button>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th style={{ width: '40px' }}>Done</th>
                  <th>Task Details</th>
                  <th>Milestone</th>
                  <th>Assigned Student</th>
                  <th>Priority</th>
                  <th>Due Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {tasks.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <input 
                        type="checkbox" 
                        checked={t.status === 'COMPLETED'} 
                        onChange={() => handleToggleTaskStatus(t)}
                        style={{ cursor: 'pointer', width: '16px', height: '16px' }}
                      />
                    </td>
                    <td>
                      <div style={{ fontWeight: 700, color: t.status === 'COMPLETED' ? '#94a3b8' : 'var(--text-main)', textDecoration: t.status === 'COMPLETED' ? 'line-through' : 'none' }}>
                        {t.title}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>{t.description}</div>
                    </td>
                    <td>
                      <span style={{ fontSize: '0.78rem', color: 'var(--text-soft)' }}>
                        {t.milestone_title?.split(':')[0] || 'Phase'}
                      </span>
                    </td>
                    <td>
                      <span style={{ fontWeight: 600 }}>{t.assigned_student_name || 'Unassigned'}</span>
                    </td>
                    <td>
                      <span style={{ 
                        fontSize: '0.74rem', 
                        fontWeight: 700, 
                        color: t.priority === 'CRITICAL' ? '#ef4444' : t.priority === 'HIGH' ? '#f59e0b' : '#3b82f6' 
                      }}>
                        {t.priority}
                      </span>
                    </td>
                    <td>{t.due_date}</td>
                    <td>
                      <StatusBadge status={t.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: SUBMISSIONS */}
      {activeTab === 'submissions' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <FileText size={20} color="#2563eb" />
                Document Submissions & Deliverable Archives
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Upload reports with version control, timeliness verification, and faculty scoring.
              </p>
            </div>
            <button onClick={() => setIsSubmitModalOpen(true)} className="btn btn-primary btn-sm">
              <Upload size={14} /> Upload Deliverable
            </button>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Deliverable Title</th>
                  <th>Version</th>
                  <th>Milestone</th>
                  <th>Submitted By</th>
                  <th>Timeliness</th>
                  <th>Status</th>
                  <th>Evaluation Score</th>
                  <th>File / Action</th>
                </tr>
              </thead>
              <tbody>
                {submissions.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{s.title}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{s.file_name} ({(s.file_size_bytes / (1024 * 1024)).toFixed(1)} MB)</div>
                    </td>
                    <td><span className="badge badge-gray">v{s.version}</span></td>
                    <td>{s.milestone_title || 'Deliverable'}</td>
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
                        <span style={{ color: 'var(--text-soft)', fontSize: '0.82rem' }}>Awaiting Marks</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        {isFacultyOrAdmin && (
                          <button 
                            onClick={() => {
                              setGradeSub({ subId: s.id, status: 'Approved', feedback: s.faculty_feedback || '', marks: s.marks_awarded || 85 });
                              setIsGradeModalOpen(true);
                            }}
                            className="btn btn-primary btn-sm"
                          >
                            Grade
                          </button>
                        )}
                        <a 
                          href={s.file_url} 
                          target="_blank" 
                          rel="noopener noreferrer" 
                          className="btn btn-secondary btn-sm"
                        >
                          View
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: REVIEWS */}
      {activeTab === 'reviews' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Award size={20} color="#2563eb" />
                Department Review & Committee Evaluations
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Review 1, Review 2, Review 3, and Final Capstone presentation scores.
              </p>
            </div>
            {isFacultyOrAdmin && (
              <button onClick={() => setIsReviewModalOpen(true)} className="btn btn-primary btn-sm">
                <Plus size={14} /> Schedule Review
              </button>
            )}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
            {reviews.map((r) => (
              <div key={r.id} style={{ border: '1px solid var(--border-light)', borderRadius: 'var(--radius-lg)', padding: '20px', backgroundColor: '#ffffff' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px', marginBottom: '12px' }}>
                  <div>
                    <span className="badge badge-blue" style={{ marginBottom: '4px' }}>{r.review_type}</span>
                    <h4 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-main)' }}>{r.title}</h4>
                    <p style={{ fontSize: '0.84rem', color: 'var(--text-soft)' }}>
                      Venue: <strong>{r.venue}</strong> • Date: <strong>{new Date(r.scheduled_date).toLocaleString()}</strong>
                    </p>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <StatusBadge status={r.status} />
                    {r.overall_marks && (
                      <div style={{ fontSize: '1.25rem', fontWeight: 900, color: '#10b981', marginTop: '4px' }}>
                        {r.overall_marks} / {r.max_marks}
                      </div>
                    )}
                  </div>
                </div>

                {/* Criteria */}
                <div style={{ marginBottom: '14px' }}>
                  <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-soft)', textTransform: 'uppercase' }}>Evaluation Criteria:</span>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                    {(r.evaluation_criteria || []).map((crit, cIdx) => (
                      <span key={cIdx} style={{ fontSize: '0.76rem', padding: '3px 8px', backgroundColor: 'var(--bg-subtle)', borderRadius: '4px', color: 'var(--text-muted)' }}>
                        {crit}
                      </span>
                    ))}
                  </div>
                </div>

                {r.overall_feedback && (
                  <div style={{ padding: '10px 14px', backgroundColor: '#f8fafc', borderLeft: '3px solid #2563eb', fontSize: '0.85rem', color: 'var(--text-main)', marginBottom: '14px' }}>
                    <strong>Committee Evaluation Feedback:</strong> "{r.overall_feedback}"
                  </div>
                )}

                {/* Individual Student Scores */}
                {r.student_evaluations && r.student_evaluations.length > 0 && (
                  <div style={{ borderTop: '1px solid var(--border-light)', paddingTop: '12px' }}>
                    <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-soft)', textTransform: 'uppercase' }}>Individual Student Evaluations:</span>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '10px', marginTop: '8px' }}>
                      {r.student_evaluations.map((ev, evIdx) => (
                        <div key={evIdx} style={{ padding: '10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, fontSize: '0.85rem' }}>
                            <span>{ev.student_name}</span>
                            <span style={{ color: '#10b981' }}>{ev.marks} marks</span>
                          </div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                            Rating: {ev.contribution_rating} • {ev.attendance ? 'Attended' : 'Absent'}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 7: GITHUB TELEMETRY */}
      {activeTab === 'github' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <GitBranch size={20} color="#2563eb" />
                GitHub Repository Telemetry & Code Activity
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Integrated repository commit activity, PRs, issues, and contributor breakdown.
              </p>
            </div>
            <button 
              onClick={handleSyncGitHub} 
              className="btn btn-secondary btn-sm"
              disabled={syncingGit}
            >
              <RefreshCw size={14} className={syncingGit ? 'spin' : ''} />
              {syncingGit ? 'Syncing...' : 'Sync Live GitHub API'}
            </button>
          </div>

          {gitActivity && gitActivity.connected ? (
            <div>
              {/* Stats Bar */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '14px', marginBottom: '24px' }}>
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#2563eb' }}>{gitActivity.commit_count}</div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Recent Commits</div>
                </div>
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#10b981' }}>{gitActivity.pull_requests_count}</div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Pull Requests</div>
                </div>
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#f59e0b' }}>{gitActivity.open_issues_count}</div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Open Issues</div>
                </div>
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.6rem', fontWeight: 800, color: gitActivity.days_since_last_commit > 14 ? '#ef4444' : '#10b981' }}>
                    {gitActivity.days_since_last_commit}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', textTransform: 'uppercase' }}>Days Since Last Commit</div>
                </div>
              </div>

              {/* Recent Commits List */}
              <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>Recent Repository Commits</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {(gitActivity.recent_commits || []).map((c, idx) => (
                  <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', borderRadius: 'var(--radius-md)', backgroundColor: '#f8fafc', border: '1px solid var(--border-light)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: '#2563eb', fontWeight: 700 }}>
                        {c.sha}
                      </span>
                      <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-main)' }}>
                        {c.message}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>
                      by <strong>{c.author}</strong> on {c.date ? new Date(c.date).toLocaleDateString() : ''}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-soft)' }}>
              <p>No live GitHub repository connected or repository URL not configured.</p>
              <p style={{ fontSize: '0.82rem', marginTop: '6px' }}>Configure repository URL in project settings to enable commit activity analysis.</p>
            </div>
          )}
        </div>
      )}

      {/* TAB 8: AI HEALTH SCORE */}
      {activeTab === 'health' && (
        <HealthScoreCard health={healthScore} onRefresh={fetchAllProjectData} />
      )}

      {/* TAB 9: CONTRIBUTION ANALYSIS */}
      {activeTab === 'contribution' && (
        <ContributionCard analysis={contribution} />
      )}

      {/* MODAL: ADD TASK */}
      <Modal isOpen={isTaskModalOpen} onClose={() => setIsTaskModalOpen(false)} title="Assign New Team Task">
        <form onSubmit={handleCreateTask}>
          <div className="form-group">
            <label className="form-label">Task Title</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Implement ViT attention block" 
              value={newTask.title} 
              onChange={(e) => setNewTask({ ...newTask, title: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              placeholder="Detailed acceptance criteria..." 
              value={newTask.description} 
              onChange={(e) => setNewTask({ ...newTask, description: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Milestone</label>
              <select 
                className="form-select" 
                value={newTask.milestone_id} 
                onChange={(e) => setNewTask({ ...newTask, milestone_id: e.target.value })}
              >
                <option value="">Select Milestone</option>
                {milestones.map((m) => (
                  <option key={m.id} value={m.id}>{m.title}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Assignee (Student)</label>
              <select 
                className="form-select" 
                value={newTask.assigned_student_id} 
                onChange={(e) => setNewTask({ ...newTask, assigned_student_id: e.target.value })}
              >
                <option value="">Select Team Member</option>
                {(team?.members || []).map((m) => (
                  <option key={m.student_id} value={m.student_id}>{m.student_name}</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Priority</label>
              <select 
                className="form-select" 
                value={newTask.priority} 
                onChange={(e) => setNewTask({ ...newTask, priority: e.target.value })}
              >
                <option value="LOW">LOW</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="HIGH">HIGH</option>
                <option value="CRITICAL">CRITICAL</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Due Date</label>
              <input 
                type="date" 
                className="form-input" 
                value={newTask.due_date} 
                onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })} 
                required 
              />
            </div>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Create & Assign Task
          </button>
        </form>
      </Modal>

      {/* MODAL: SUBMIT DELIVERABLE */}
      <Modal isOpen={isSubmitModalOpen} onClose={() => setIsSubmitModalOpen(false)} title="Upload Milestone Deliverable">
        <form onSubmit={handleUploadSubmission}>
          <div className="form-group">
            <label className="form-label">Associated Milestone</label>
            <select 
              className="form-select" 
              value={newSubmission.milestone_id} 
              onChange={(e) => setNewSubmission({ ...newSubmission, milestone_id: e.target.value })} 
              required
            >
              <option value="">Select Milestone Deliverable Target</option>
              {milestones.map((m) => (
                <option key={m.id} value={m.id}>{m.title} (Due: {m.due_date})</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Submission Title</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Milestone 3 Architecture & Microservices Specification" 
              value={newSubmission.title} 
              onChange={(e) => setNewSubmission({ ...newSubmission, title: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Student Notes / Summary</label>
            <textarea 
              className="form-textarea" 
              rows="2" 
              placeholder="Key contributions and methodology notes..." 
              value={newSubmission.notes} 
              onChange={(e) => setNewSubmission({ ...newSubmission, notes: e.target.value })} 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Document File (PDF, DOCX, ZIP, PPTX - Max 25MB)</label>
            <input 
              type="file" 
              className="form-input" 
              onChange={(e) => setNewSubmission({ ...newSubmission, file: e.target.files[0] })} 
              required 
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Submit Deliverable
          </button>
        </form>
      </Modal>

      {/* MODAL: GRADE SUBMISSION */}
      <Modal isOpen={isGradeModalOpen} onClose={() => setIsGradeModalOpen(false)} title="Evaluate & Grade Deliverable">
        <form onSubmit={handleGradeSubmission}>
          <div className="form-group">
            <label className="form-label">Decision Status</label>
            <select 
              className="form-select" 
              value={gradeSub.status} 
              onChange={(e) => setGradeSub({ ...gradeSub, status: e.target.value })}
            >
              <option value="Approved">Approved</option>
              <option value="Under Review">Under Review (Requires minor edits)</option>
              <option value="Rejected">Rejected (Major revision required)</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Marks Awarded (Out of 100)</label>
            <input 
              type="number" 
              min="0" 
              max="100" 
              className="form-input" 
              value={gradeSub.marks} 
              onChange={(e) => setGradeSub({ ...gradeSub, marks: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Faculty Review Feedback Comments</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              placeholder="Detailed critique on rigor, implementation, and formatting..." 
              value={gradeSub.feedback} 
              onChange={(e) => setGradeSub({ ...gradeSub, feedback: e.target.value })} 
              required 
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Commit Faculty Evaluation
          </button>
        </form>
      </Modal>

      {/* MODAL: SCHEDULE REVIEW */}
      <Modal isOpen={isReviewModalOpen} onClose={() => setIsReviewModalOpen(false)} title="Schedule Department Review">
        <form onSubmit={handleScheduleReview}>
          <div className="form-group">
            <label className="form-label">Review Stage</label>
            <select 
              className="form-select" 
              value={newReview.review_type} 
              onChange={(e) => setNewReview({ ...newReview, review_type: e.target.value })}
            >
              <option value="Review 1">Review 1 (Concept & Literature Defense)</option>
              <option value="Review 2">Review 2 (Architecture & Mid-term Demo)</option>
              <option value="Review 3">Review 3 (Testing & Pre-final Audit)</option>
              <option value="Final Review">Final Review (Capstone Presentation & Thesis)</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Review Title</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Phase 2 Mid-term Architecture & Prototype Defense" 
              value={newReview.title} 
              onChange={(e) => setNewReview({ ...newReview, title: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Date & Time</label>
              <input 
                type="datetime-local" 
                className="form-input" 
                value={newReview.scheduled_date} 
                onChange={(e) => setNewReview({ ...newReview, scheduled_date: e.target.value })} 
                required 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Venue / Room</label>
              <input 
                type="text" 
                className="form-input" 
                value={newReview.venue} 
                onChange={(e) => setNewReview({ ...newReview, venue: e.target.value })} 
                required 
              />
            </div>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Schedule & Notify Team
          </button>
        </form>
      </Modal>

      {/* MODAL: ADD TEAM MEMBER */}
      <Modal isOpen={isAddMemberModalOpen} onClose={() => setIsAddMemberModalOpen(false)} title="Add Student to Project Team">
        <form onSubmit={handleAddMember}>
          <div className="form-group">
            <label className="form-label">Select Student</label>
            <select 
              className="form-select" 
              value={newMember.student_id} 
              onChange={(e) => setNewMember({ ...newMember, student_id: e.target.value })} 
              required
            >
              <option value="">Select Department Student</option>
              {studentsList.map((s) => (
                <option key={s.id} value={s.id}>{s.full_name} ({s.roll_number || s.email})</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Team Role</label>
            <select 
              className="form-select" 
              value={newMember.role} 
              onChange={(e) => setNewMember({ ...newMember, role: e.target.value })}
            >
              <option value="Team Leader">Team Leader</option>
              <option value="Developer">Developer</option>
              <option value="Research">Research</option>
              <option value="Documentation">Documentation</option>
              <option value="Testing">Testing</option>
              <option value="Other">Other</option>
            </select>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Add Member
          </button>
        </form>
      </Modal>

    </div>
  );
};
