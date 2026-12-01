import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Activity, ShieldCheck, Lock, Mail, User, Building, Key, CheckCircle, ArrowLeft } from 'lucide-react';

export const SignUpPage = () => {
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
    role: 'STUDENT',
    department: 'Computer Science & Engineering',
    department_code: 'CSE',
    auth_key: '',
    roll_number: '',
    faculty_id: '',
    designation: '',
    academic_year: '2025-2026',
    year: 'IV',
    section: 'A',
    assigned_class: '',
    max_guide_capacity: 6,
    specialization: '',
    phone: ''
  });

  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const { register } = useAuth();
  const navigate = useNavigate();

  const isPrivilegedRole = ['PROJECT_GUIDE', 'COORDINATOR', 'PROJECT_COORDINATOR', 'DEPARTMENT_ADMIN', 'HOD', 'CLASS_ADVISOR'].includes(formData.role);

  const departmentsList = [
    { name: 'Computer Science & Engineering', code: 'CSE' },
    { name: 'Artificial Intelligence & Machine Learning', code: 'AIML' },
    { name: 'Electronics & Communication Engineering', code: 'ECE' },
    { name: 'Artificial Intelligence & Data Science', code: 'AI&DS' },
    { name: 'Electrical & Electronics Engineering', code: 'EEE' },
    { name: 'Mechanical Engineering', code: 'MECH' },
    { name: 'Civil Engineering', code: 'CIVIL' }
  ];

  const handleDeptChange = (e) => {
    const selectedDept = departmentsList.find(d => d.name === e.target.value);
    setFormData({
      ...formData,
      department: e.target.value,
      department_code: selectedDept ? selectedDept.code : 'CSE'
    });
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMessage('');

    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match.');
      return;
    }

    if (formData.password.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }

    if (isPrivilegedRole && !formData.auth_key.trim()) {
      setError('Department Authorization Passkey is required for privileged faculty/administrative roles.');
      return;
    }

    setLoading(true);
    try {
      await register(formData);
      setSuccessMessage('Registration successful! Redirecting you to login portal...');
      setTimeout(() => {
        navigate('/login', { state: { registeredEmail: formData.email } });
      }, 1800);
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Please review your details.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#0f172a', padding: '24px' }}>
      <div style={{ maxWidth: '580px', width: '100%' }}>
        {/* Logo & Header */}
        <div style={{ textAlign: 'center', marginBottom: '28px' }}>
          <div style={{ 
            width: '56px', 
            height: '56px', 
            background: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)', 
            borderRadius: '16px', 
            display: 'inline-flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            color: '#ffffff',
            boxShadow: '0 8px 24px rgba(37, 99, 235, 0.4)',
            marginBottom: '14px'
          }}>
            <Activity size={32} strokeWidth={2.5} />
          </div>
          <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: '#ffffff', letterSpacing: '-0.02em' }}>
            Create ProjectPulse Account
          </h1>
          <p style={{ fontSize: '0.88rem', color: '#94a3b8', marginTop: '6px' }}>
            College Department Academic Project Lifecycle & Review Management
          </p>
        </div>

        {/* Card */}
        <div style={{ backgroundColor: '#ffffff', borderRadius: '16px', padding: '32px', boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3)' }}>
          {error && (
            <div style={{ padding: '12px 14px', backgroundColor: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', color: '#991b1b', fontSize: '0.85rem', marginBottom: '18px' }}>
              {error}
            </div>
          )}

          {successMessage && (
            <div style={{ padding: '14px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0', borderRadius: '8px', color: '#065f46', fontSize: '0.88rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '18px' }}>
              <CheckCircle size={18} color="#10b981" />
              <span>{successMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            {/* Full Name */}
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Full Name *</label>
              <div style={{ position: 'relative' }}>
                <User size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                <input 
                  type="text" 
                  name="full_name"
                  className="form-input" 
                  style={{ paddingLeft: '40px' }}
                  placeholder="e.g. Aarav Patel or Dr. K. Sharma"
                  value={formData.full_name}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            {/* Institutional Email */}
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Institutional Email *</label>
              <div style={{ position: 'relative' }}>
                <Mail size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                <input 
                  type="email" 
                  name="email"
                  className="form-input" 
                  style={{ paddingLeft: '40px' }}
                  placeholder="e.g. student@pulse.edu or faculty@pulse.edu"
                  value={formData.email}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            {/* Role Selection */}
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Academic Role *</label>
              <select 
                name="role"
                value={formData.role}
                onChange={handleChange}
                className="form-select"
                required
              >
                <option value="STUDENT">Student</option>
                <option value="PROJECT_GUIDE">Project Guide / Faculty Mentor</option>
                <option value="PROJECT_COORDINATOR">Project Coordinator</option>
                <option value="CLASS_ADVISOR">Class Advisor</option>
                <option value="HOD">Head of Department (HOD)</option>
              </select>
              <span style={{ fontSize: '0.74rem', color: '#64748b', marginTop: '4px', display: 'block' }}>
                {formData.role === 'STUDENT' ? 'Student account for project proposal, teams, deliverables, and defense evaluations.' : 'Faculty/Admin accounts require a Department Passkey to prevent unauthorized registrations.'}
              </span>
            </div>

            {/* Department Selection */}
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Department *</label>
              <div style={{ position: 'relative' }}>
                <Building size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                <select
                  name="department"
                  value={formData.department}
                  onChange={handleDeptChange}
                  className="form-select"
                  style={{ paddingLeft: '40px' }}
                  required
                >
                  {departmentsList.map(d => (
                    <option key={d.code} value={d.name}>{d.name} ({d.code})</option>
                  ))}
                </select>
              </div>
            </div>

            {/* Student Specific Fields */}
            {formData.role === 'STUDENT' && (
              <div style={{ padding: '14px', backgroundColor: '#f0f9ff', border: '1px solid #bae6fd', borderRadius: '10px', marginBottom: '16px' }}>
                <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#0369a1', marginBottom: '8px' }}>
                  Student Academic Enrollment Details
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Register / Roll Number *</label>
                    <input 
                      type="text" 
                      name="roll_number"
                      className="form-input" 
                      placeholder="e.g. 22AIML042"
                      value={formData.roll_number}
                      onChange={handleChange}
                      required
                    />
                  </div>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Academic Year</label>
                    <input 
                      type="text" 
                      name="academic_year"
                      className="form-input" 
                      placeholder="2025-2026"
                      value={formData.academic_year}
                      onChange={handleChange}
                    />
                  </div>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Year of Study</label>
                    <select name="year" value={formData.year} onChange={handleChange} className="form-select">
                      <option value="IV">IV (Final Year)</option>
                      <option value="III">III (Third Year)</option>
                      <option value="II">II (Second Year)</option>
                    </select>
                  </div>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Section</label>
                    <select name="section" value={formData.section} onChange={handleChange} className="form-select">
                      <option value="A">Section A</option>
                      <option value="B">Section B</option>
                      <option value="C">Section C</option>
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* Faculty Specific Fields */}
            {formData.role !== 'STUDENT' && (
              <div style={{ padding: '14px', backgroundColor: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', marginBottom: '16px' }}>
                <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#334155', marginBottom: '8px' }}>
                  Faculty & Administrative Credentials
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Faculty ID *</label>
                    <input 
                      type="text" 
                      name="faculty_id"
                      className="form-input" 
                      placeholder="e.g. FAC-AIML-012"
                      value={formData.faculty_id}
                      onChange={handleChange}
                      required
                    />
                  </div>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" style={{ fontSize: '0.78rem' }}>Designation</label>
                    <input 
                      type="text" 
                      name="designation"
                      className="form-input" 
                      placeholder="e.g. Associate Professor"
                      value={formData.designation}
                      onChange={handleChange}
                    />
                  </div>
                  {formData.role === 'PROJECT_GUIDE' && (
                    <>
                      <div className="form-group" style={{ marginBottom: 0 }}>
                        <label className="form-label" style={{ fontSize: '0.78rem' }}>Max Guide Capacity (Projects)</label>
                        <input 
                          type="number" 
                          name="max_guide_capacity"
                          className="form-input" 
                          min="1"
                          max="12"
                          value={formData.max_guide_capacity}
                          onChange={handleChange}
                        />
                      </div>
                      <div className="form-group" style={{ marginBottom: 0 }}>
                        <label className="form-label" style={{ fontSize: '0.78rem' }}>Specialization Area</label>
                        <input 
                          type="text" 
                          name="specialization"
                          className="form-input" 
                          placeholder="e.g. Computer Vision / NLP"
                          value={formData.specialization}
                          onChange={handleChange}
                        />
                      </div>
                    </>
                  )}
                  {formData.role === 'CLASS_ADVISOR' && (
                    <div className="form-group" style={{ gridColumn: 'span 2', marginBottom: 0 }}>
                      <label className="form-label" style={{ fontSize: '0.78rem' }}>Assigned Class & Section *</label>
                      <input 
                        type="text" 
                        name="assigned_class"
                        className="form-input" 
                        placeholder="e.g. IV AIML A"
                        value={formData.assigned_class}
                        onChange={handleChange}
                        required
                      />
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Optional Phone Number */}
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Contact Phone (Optional)</label>
              <input 
                type="text" 
                name="phone"
                className="form-input" 
                placeholder="+91 98410 00000"
                value={formData.phone}
                onChange={handleChange}
              />
            </div>

            {/* Passkey Authorization for Privileged Roles */}
            {isPrivilegedRole && (
              <div style={{ padding: '14px', backgroundColor: '#fffbeb', border: '1px solid #fde68a', borderRadius: '10px', marginBottom: '18px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                  <ShieldCheck size={18} color="#d97706" />
                  <span style={{ fontSize: '0.84rem', fontWeight: 700, color: '#92400e' }}>
                    Department Authorization Passkey
                  </span>
                </div>
                <p style={{ fontSize: '0.76rem', color: '#78350f', marginBottom: '10px' }}>
                  Enter your Department Passkey (e.g. <code>PULSE2026</code> or <code>CSE-ADMIN-KEY</code>).
                </p>
                <div style={{ position: 'relative' }}>
                  <Key size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                  <input 
                    type="password" 
                    name="auth_key"
                    className="form-input" 
                    style={{ paddingLeft: '40px' }}
                    placeholder="Enter Department Passkey"
                    value={formData.auth_key}
                    onChange={handleChange}
                    required={isPrivilegedRole}
                  />
                </div>
              </div>
            )}

            {/* Password & Confirm Password */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '14px' }}>
              <div className="form-group">
                <label className="form-label" style={{ fontSize: '0.82rem' }}>Password *</label>
                <div style={{ position: 'relative' }}>
                  <Lock size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                  <input 
                    type="password" 
                    name="password"
                    className="form-input" 
                    style={{ paddingLeft: '40px' }}
                    placeholder="••••••••"
                    value={formData.password}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" style={{ fontSize: '0.82rem' }}>Confirm Password *</label>
                <div style={{ position: 'relative' }}>
                  <Lock size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                  <input 
                    type="password" 
                    name="confirm_password"
                    className="form-input" 
                    style={{ paddingLeft: '40px' }}
                    placeholder="••••••••"
                    value={formData.confirm_password}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>
            </div>

            <button 
              type="submit" 
              className="btn btn-primary" 
              style={{ width: '100%', padding: '12px', marginTop: '10px' }}
              disabled={loading}
            >
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          {/* Back to Login Link */}
          <div style={{ marginTop: '24px', textAlign: 'center', borderTop: '1px solid #e2e8f0', paddingTop: '18px' }}>
            <span style={{ fontSize: '0.84rem', color: '#64748b' }}>
              Already registered?{' '}
            </span>
            <Link 
              to="/login" 
              style={{ fontSize: '0.84rem', fontWeight: 700, color: '#2563eb', textDecoration: 'none' }}
            >
              Sign In to Portal
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
