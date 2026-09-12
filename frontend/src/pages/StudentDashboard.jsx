import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { ProgressBar } from '../components/ProgressBar';
import { HealthScoreCard } from '../components/HealthScoreCard';
import { 
  FolderKanban, 
  Users, 
  CheckSquare, 
  Calendar, 
  Clock, 
  MessageSquare, 
  Award, 
  GitBranch, 
  ArrowUpRight, 
  Upload,
  Plus
} from 'lucide-react';

export const StudentDashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const res = await api.get('/analytics/student-overview');
      setData(res.data);
    } catch (err) {
      console.error(err);
      setError('Failed to load student dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="page-body">
        <p style={{ color: 'var(--text-soft)' }}>Loading student workspace...</p>
      </div>
    );
  }

  if (error || !data || !data.has_project) {
    return (
      <div className="page-body">
        <div className="card" style={{ textAlign: 'center', padding: '40px 20px' }}>
          <FolderKanban size={48} color="#94a3b8" style={{ margin: '0 auto 16px' }} />
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginBottom: '8px' }}>
            No Active Project Enrolled
          </h2>
          <p style={{ color: 'var(--text-soft)', maxWidth: '480px', margin: '0 auto 20px' }}>
            You have not been assigned to a project team or your registration is pending coordinator approval.
          </p>
          <button onClick={() => navigate('/projects')} className="btn btn-primary">
            Explore Department Projects
          </button>
        </div>
      </div>
    );
  }

  const { project, team, health_score, health_category, tasks_summary, current_milestone, upcoming_review, recent_feedback, next_deadline } = data;

  return (
    <div className="page-body">
      {/* Top Header */}
      <div className="page-header">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#2563eb', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              {project?.project_id}
            </span>
            <StatusBadge status={project?.status} />
          </div>
          <h1 className="page-title" style={{ fontSize: '1.5rem', lineHeight: 1.3 }}>
            {project?.title}
          </h1>
          <p className="page-subtitle">
            Guide: <strong>{project?.guide_name || 'Assigned Faculty'}</strong> • Domain: {project?.domain} • Team Size: {team?.members?.length || 1}
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button 
            onClick={() => navigate(`/projects/${project?.project_id}?tab=submissions`)}
            className="btn btn-primary"
          >
            <Upload size={16} />
            Submit Deliverable
          </button>
          <button 
            onClick={() => navigate(`/projects/${project?.project_id}`)}
            className="btn btn-secondary"
          >
            Project Details <ArrowUpRight size={16} />
          </button>
        </div>
      </div>

      {/* KPI Cards from Section 5 */}
      <div className="kpi-grid">
        {/* Card 1: PROJECT HEALTH */}
        <div className="kpi-card" style={{ borderTop: `4px solid ${health_score >= 75 ? '#10b981' : health_score >= 50 ? '#f59e0b' : '#ef4444'}` }}>
          <div className="kpi-header">
            <span className="kpi-title">Project Health</span>
            <StatusBadge status={health_category} type="health" />
          </div>
          <div className="kpi-value" style={{ color: health_score >= 75 ? '#10b981' : health_score >= 50 ? '#f59e0b' : '#ef4444' }}>
            {health_score} <span style={{ fontSize: '1rem', color: 'var(--text-soft)', fontWeight: 500 }}>/ 100</span>
          </div>
          <div className="kpi-footer">
            <span>AI diagnostic index active</span>
          </div>
        </div>

        {/* Card 2: CURRENT MILESTONE */}
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Current Milestone</span>
            <Calendar size={18} color="#2563eb" />
          </div>
          <div style={{ fontSize: '1.05rem', fontWeight: 800, color: 'var(--text-main)', marginBottom: '8px', minHeight: '44px', display: 'flex', alignItems: 'center' }}>
            {current_milestone?.title || 'Milestone 3: Design & Architecture'}
          </div>
          <ProgressBar progress={current_milestone?.completion_percentage || 72} />
        </div>

        {/* Card 3: TASKS */}
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">My Assigned Tasks</span>
            <CheckSquare size={18} color="#10b981" />
          </div>
          <div className="kpi-value">
            {tasks_summary?.completed} <span style={{ fontSize: '1.2rem', color: 'var(--text-soft)' }}>/ {tasks_summary?.total_assigned}</span>
          </div>
          <div className="kpi-footer">
            <span>Team total: {tasks_summary?.team_completed} of {tasks_summary?.team_total} done</span>
          </div>
        </div>

        {/* Card 4: NEXT DEADLINE */}
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Next Deadline</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '1.35rem', fontWeight: 800, color: 'var(--text-main)', margin: '4px 0' }}>
            {next_deadline ? new Date(next_deadline).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) : '15 May 2026'}
          </div>
          <div className="kpi-footer">
            <span>For {current_milestone?.title?.split(':')[0] || 'Deliverable'}</span>
          </div>
        </div>
      </div>

      {/* Main Grid: Health & Review Schedules */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '24px', marginBottom: '24px' }}>
        
        {/* Team Members Roster */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <Users size={18} color="#2563eb" />
              Project Team Roster
            </h3>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>{team?.name}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {(team?.members || []).map((m, idx) => (
              <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 12px', borderRadius: 'var(--radius-md)', backgroundColor: '#f8fafc', border: '1px solid var(--border-light)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{ width: '32px', height: '32px', borderRadius: '50%', backgroundColor: '#dbeafe', color: '#1e40af', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: '0.8rem' }}>
                    {m.student_name.charAt(0)}
                  </div>
                  <div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-main)' }}>{m.student_name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{m.roll_number || 'Student'}</div>
                  </div>
                </div>
                <span className="badge badge-blue">
                  {m.role}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Upcoming Review & Guide Feedback */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Review Schedule Card */}
          <div className="card" style={{ flex: 1 }}>
            <div className="card-header">
              <h3 className="card-title">
                <Award size={18} color="#f59e0b" />
                Next Formal Review
              </h3>
              {upcoming_review ? (
                <span className="badge badge-attention">Scheduled</span>
              ) : (
                <span className="badge badge-gray">None Scheduled</span>
              )}
            </div>
            {upcoming_review ? (
              <div>
                <h4 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                  {upcoming_review.title}
                </h4>
                <p style={{ fontSize: '0.84rem', color: 'var(--text-soft)', marginBottom: '8px' }}>
                  Venue: <strong>{upcoming_review.venue}</strong>
                </p>
                <div style={{ padding: '8px 12px', backgroundColor: '#f1f5f9', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem', color: '#1e293b' }}>
                  Scheduled Date: <strong>{new Date(upcoming_review.scheduled_date).toLocaleString()}</strong>
                </div>
              </div>
            ) : (
              <p style={{ fontSize: '0.86rem', color: 'var(--text-soft)' }}>
                No review is currently pending in this academic cycle.
              </p>
            )}
          </div>

          {/* Recent Guide Feedback */}
          <div className="card" style={{ flex: 1 }}>
            <div className="card-header">
              <h3 className="card-title">
                <MessageSquare size={18} color="#10b981" />
                Recent Guide Feedback
              </h3>
              {recent_feedback?.score && (
                <span className="badge badge-healthy">Marks: {recent_feedback.score}/100</span>
              )}
            </div>
            {recent_feedback ? (
              <div>
                <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#2563eb', marginBottom: '4px' }}>
                  {recent_feedback.milestone}
                </div>
                <blockquote style={{ fontSize: '0.86rem', color: 'var(--text-muted)', fontStyle: 'italic', borderLeft: '3px solid #10b981', paddingLeft: '10px' }}>
                  "{recent_feedback.feedback}"
                </blockquote>
              </div>
            ) : (
              <p style={{ fontSize: '0.86rem', color: 'var(--text-soft)' }}>
                Your guide has not submitted comments on recent deliverables yet.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
