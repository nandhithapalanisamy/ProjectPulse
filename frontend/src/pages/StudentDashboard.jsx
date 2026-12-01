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
  Plus,
  CheckCircle,
  AlertCircle,
  Edit3
} from 'lucide-react';

export const StudentDashboard = () => {
  const [data, setData] = useState(null);
  const [latestReview, setLatestReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      await fetchDashboardDataSilently();
    } catch (err) {
      console.error(err);
      setError('Failed to load student dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  const fetchDashboardDataSilently = async () => {
    try {
      const res = await api.get('/analytics/student-overview');
      setData(res.data);

      if (res.data?.has_project && res.data?.project?.project_id) {
        const revRes = await api.get(`/reviews/project/${res.data.project.project_id}`).catch(() => ({ data: [] }));
        const revs = revRes.data || [];
        const completed = revs.filter(r => r.status === 'Completed' || r.status === 'Approved');
        if (completed.length > 0) {
          // Sort by review_stage descending
          completed.sort((a, b) => b.review_stage - a.review_stage);
          setLatestReview(completed[0]);
        }
      }
    } catch (err) {
      // quiet catch
    }
  };

  if (loading) {
    return (
      <div className="page-body">
        <p style={{ color: 'var(--text-soft)', fontWeight: 600 }}>Loading student workspace...</p>
      </div>
    );
  }

  if (error || !data || !data.has_project) {
    return (
      <div className="page-body">
        <div className="card" style={{ textAlign: 'center', padding: '50px 24px' }}>
          <FolderKanban size={52} color="#94a3b8" style={{ margin: '0 auto 16px' }} />
          <h2 style={{ fontSize: '1.45rem', fontWeight: 800, marginBottom: '8px' }}>
            No Active Project Enrolled
          </h2>
          <p style={{ color: 'var(--text-soft)', maxWidth: '480px', margin: '0 auto 24px', lineHeight: 1.5 }}>
            You have not been assigned to a project team or your registration proposal is pending coordinator approval.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '12px' }}>
            <button onClick={() => navigate('/projects/new')} className="btn btn-primary">
              <Plus size={16} /> Propose / Register New Project
            </button>
            <button onClick={() => navigate('/projects')} className="btn btn-secondary">
              Explore Department Projects
            </button>
          </div>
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
            <span style={{ fontSize: '0.84rem', fontWeight: 800, color: '#2563eb', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              {project?.project_id}
            </span>
            <StatusBadge status={project?.status} />
            <span style={{ fontSize: '0.78rem', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#eff6ff', color: '#1d4ed8', fontWeight: 700 }}>
              Stage: {project?.current_stage || 'Review 0'}
            </span>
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
            onClick={() => navigate(`/projects/${project?.project_id}?tab=reviews`)}
            className="btn btn-primary"
          >
            <Award size={16} />
            Review Lifecycle
          </button>
          <button 
            onClick={() => navigate(`/projects/${project?.project_id}`)}
            className="btn btn-secondary"
          >
            Project Details <ArrowUpRight size={16} />
          </button>
        </div>
      </div>

      {/* KPI Cards */}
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
            <span>Dynamic AI diagnostic score</span>
          </div>
        </div>

        {/* Card 2: OVERALL COMPLETION */}
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Academic Progress</span>
            <Calendar size={18} color="#2563eb" />
          </div>
          <div style={{ fontSize: '1.4rem', fontWeight: 900, color: '#2563eb', marginBottom: '8px' }}>
            {project?.completion_percentage || 0}%
          </div>
          <ProgressBar progress={project?.completion_percentage || 0} />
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
            <span>Team: {tasks_summary?.team_completed} of {tasks_summary?.team_total} done</span>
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

      {/* LATEST REVIEW RESULT / FEEDBACK (Requirement 15) */}
      {latestReview && (
        <div className="card" style={{ marginBottom: '24px', borderLeft: '5px solid #10b981' }}>
          <div className="card-header">
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span className="badge badge-healthy">LATEST REVIEW RESULT</span>
                <span className="badge badge-blue">{latestReview.review_type}</span>
              </div>
              <h3 className="card-title" style={{ fontSize: '1.15rem', marginTop: '4px' }}>
                {latestReview.title}
              </h3>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '1.35rem', fontWeight: 900, color: '#10b981' }}>
                Score: {latestReview.overall_marks}/100
              </div>
              <span className="badge badge-healthy">
                {latestReview.rating || 'GOOD'}
              </span>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', marginBottom: '16px' }}>
            {/* Completed */}
            <div style={{ padding: '12px', backgroundColor: '#ecfdf5', borderRadius: '8px', border: '1px solid #a7f3d0' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#047857', textTransform: 'uppercase' }}>Completed:</span>
              <ul style={{ listStyle: 'none', padding: 0, marginTop: '6px', fontSize: '0.82rem', color: '#065f46' }}>
                {(latestReview.completed_items && latestReview.completed_items.length > 0 ? latestReview.completed_items : ['✓ Literature Survey', '✓ Problem Statement', '✓ Methodology']).map((c, i) => (
                  <li key={i} style={{ marginBottom: '3px' }}>{c}</li>
                ))}
              </ul>
            </div>

            {/* Needs Improvement */}
            <div style={{ padding: '12px', backgroundColor: '#fffbeb', borderRadius: '8px', border: '1px solid #fde68a' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#b45309', textTransform: 'uppercase' }}>Needs Improvement:</span>
              <ul style={{ listStyle: 'none', padding: 0, marginTop: '6px', fontSize: '0.82rem', color: '#92400e' }}>
                {(latestReview.needs_improvement && latestReview.needs_improvement.length > 0 ? latestReview.needs_improvement : ['• Testing documentation', '• Database explanation', '• Individual contribution evidence']).map((n, i) => (
                  <li key={i} style={{ marginBottom: '3px' }}>{n}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Required Improvements & Action */}
          <div style={{ padding: '12px', backgroundColor: '#f8fafc', borderRadius: '8px', border: '1px solid var(--border-light)', marginBottom: '14px' }}>
            <span style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--text-main)', textTransform: 'uppercase' }}>Required Improvements Before Next Review:</span>
            <div style={{ marginTop: '6px', fontSize: '0.84rem' }}>
              {(latestReview.required_improvements && latestReview.required_improvements.length > 0 ? latestReview.required_improvements : ['1. Add more test cases.', '2. Improve documentation.', '3. Update architecture diagram.']).map((r, i) => (
                <div key={i} style={{ marginBottom: '3px', fontWeight: 600, color: 'var(--text-main)' }}>{r}</div>
              ))}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px', fontSize: '0.84rem' }}>
            <div>
              <strong>Reviewer Comments:</strong> "{latestReview.reviewer_comments || latestReview.overall_feedback || 'Good work on project milestones.'}"
            </div>
            <div>
              <strong>Next Action:</strong> {latestReview.next_action || 'Prepare architecture blueprints and prototype demo.'}
            </div>
          </div>
        </div>
      )}

      {/* Main Grid: Team Roster & Upcoming Reviews */}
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

        {/* Upcoming Review Schedule Card */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <Award size={18} color="#f59e0b" />
              Next Scheduled Review
            </h3>
            {upcoming_review ? (
              <span className="badge badge-attention">Scheduled</span>
            ) : (
              <span className="badge badge-gray">None Pending</span>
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
              <div style={{ padding: '10px 14px', backgroundColor: '#eff6ff', borderRadius: 'var(--radius-sm)', fontSize: '0.84rem', color: '#1e3a8a', border: '1px solid #bfdbfe' }}>
                Scheduled Date: <strong>{new Date(upcoming_review.scheduled_date).toLocaleDateString()}</strong> at <strong>{upcoming_review.scheduled_time || '10:00 AM'}</strong>
              </div>
              <div style={{ marginTop: '16px' }}>
                <button 
                  onClick={() => navigate(`/projects/${project?.project_id}?tab=reviews`)}
                  className="btn btn-primary btn-sm"
                >
                  View Review Details
                </button>
              </div>
            </div>
          ) : (
            <p style={{ fontSize: '0.86rem', color: 'var(--text-soft)' }}>
              All reviews up to current milestone have been evaluated. Check back soon for the next review slot.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
