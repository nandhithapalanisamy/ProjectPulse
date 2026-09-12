import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { CheckSquare, Clock, Filter, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const TaskBoardPage = () => {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  const { user } = useAuth();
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
        fetchTasksForProject(firstId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTasksForProject = async (pId) => {
    try {
      const res = await api.get(`/tasks/project/${pId}`);
      setTasks(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    fetchTasksForProject(pId);
  };

  const handleToggle = async (t) => {
    const nextStatus = t.status === 'COMPLETED' ? 'TODO' : 'COMPLETED';
    try {
      await api.put(`/tasks/${t.id}`, { status: nextStatus });
      fetchTasksForProject(selectedProjectId);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Project Tasks Management</h1>
          <p className="page-subtitle">Track deliverables breakdown, individual ownership, and completion.</p>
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

      {/* Task Matrix */}
      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>Done</th>
                <th>Task Title & Scope</th>
                <th>Milestone Link</th>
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
                      onChange={() => handleToggle(t)}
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
                    <span style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>
                      {t.milestone_title?.split(':')[0] || 'Milestone'}
                    </span>
                  </td>
                  <td>
                    <span style={{ fontWeight: 600 }}>{t.assigned_student_name || 'Unassigned'}</span>
                  </td>
                  <td>
                    <span style={{ 
                      fontSize: '0.75rem', 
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
    </div>
  );
};
