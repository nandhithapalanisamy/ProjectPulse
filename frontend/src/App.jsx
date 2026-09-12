import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Sidebar } from './components/Sidebar';
import { Navbar } from './components/Navbar';
import { LoginPage } from './pages/LoginPage';
import { StudentDashboard } from './pages/StudentDashboard';
import { GuideDashboard } from './pages/GuideDashboard';
import { CoordinatorDashboard } from './pages/CoordinatorDashboard';
import { AdminDashboard } from './pages/AdminDashboard';
import { ProjectsListPage } from './pages/ProjectsListPage';
import { ProjectDetailsPage } from './pages/ProjectDetailsPage';
import { NewProjectPage } from './pages/NewProjectPage';
import { TaskBoardPage } from './pages/TaskBoardPage';
import { SubmissionsPage } from './pages/SubmissionsPage';
import { ReviewsPage } from './pages/ReviewsPage';
import { NotificationsPage } from './pages/NotificationsPage';

const ProtectedLayout = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#f8fafc' }}>
        <p style={{ color: '#64748b', fontWeight: 600 }}>Loading ProjectPulse Workspace...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="app-layout">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-content">
        <Navbar onToggleSidebar={() => setSidebarOpen(!sidebarOpen)} />
        <main style={{ flex: 1 }}>
          {children}
        </main>
      </div>
    </div>
  );
};

const RootRedirect = () => {
  const { role, isAuthenticated, loading } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (role === 'STUDENT') return <Navigate to="/student" replace />;
  if (role === 'PROJECT_GUIDE') return <Navigate to="/guide" replace />;
  if (role === 'COORDINATOR') return <Navigate to="/coordinator" replace />;
  if (role === 'DEPARTMENT_ADMIN') return <Navigate to="/admin" replace />;
  return <Navigate to="/projects" replace />;
};

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route path="/" element={<RootRedirect />} />
          
          <Route path="/student" element={
            <ProtectedLayout>
              <StudentDashboard />
            </ProtectedLayout>
          } />

          <Route path="/guide" element={
            <ProtectedLayout>
              <GuideDashboard />
            </ProtectedLayout>
          } />

          <Route path="/coordinator" element={
            <ProtectedLayout>
              <CoordinatorDashboard />
            </ProtectedLayout>
          } />

          <Route path="/admin" element={
            <ProtectedLayout>
              <AdminDashboard />
            </ProtectedLayout>
          } />

          <Route path="/projects" element={
            <ProtectedLayout>
              <ProjectsListPage />
            </ProtectedLayout>
          } />

          <Route path="/projects/my" element={
            <ProtectedLayout>
              <StudentDashboard />
            </ProtectedLayout>
          } />

          <Route path="/projects/new" element={
            <ProtectedLayout>
              <NewProjectPage />
            </ProtectedLayout>
          } />

          <Route path="/projects/:projectId" element={
            <ProtectedLayout>
              <ProjectDetailsPage />
            </ProtectedLayout>
          } />

          <Route path="/tasks" element={
            <ProtectedLayout>
              <TaskBoardPage />
            </ProtectedLayout>
          } />

          <Route path="/submissions" element={
            <ProtectedLayout>
              <SubmissionsPage />
            </ProtectedLayout>
          } />

          <Route path="/reviews" element={
            <ProtectedLayout>
              <ReviewsPage />
            </ProtectedLayout>
          } />

          <Route path="/notifications" element={
            <ProtectedLayout>
              <NotificationsPage />
            </ProtectedLayout>
          } />

          <Route path="/users" element={
            <ProtectedLayout>
              <AdminDashboard />
            </ProtectedLayout>
          } />

          <Route path="/analytics" element={
            <ProtectedLayout>
              <CoordinatorDashboard />
            </ProtectedLayout>
          } />

          <Route path="/settings" element={
            <ProtectedLayout>
              <AdminDashboard />
            </ProtectedLayout>
          } />

          {/* Catch-all */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
