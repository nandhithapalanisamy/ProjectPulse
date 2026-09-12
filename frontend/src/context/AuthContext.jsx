import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('projectpulse_token') || null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('projectpulse_token');
      if (storedToken) {
        try {
          const res = await api.get('/auth/me');
          setUser(res.data);
        } catch (err) {
          console.error("Auth init error:", err);
          logout();
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem('projectpulse_token', access_token);
    localStorage.setItem('projectpulse_user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const logout = () => {
    localStorage.removeItem('projectpulse_token');
    localStorage.removeItem('projectpulse_user');
    setToken(null);
    setUser(null);
  };

  // Quick switcher for evaluator demo convenience
  const quickLoginAs = async (roleName) => {
    let email = 'aarav.patel@student.pulse.edu';
    if (roleName === 'COORDINATOR') email = 'coordinator@pulse.edu';
    else if (roleName === 'PROJECT_GUIDE' || roleName === 'GUIDE') email = 'guide.sharma@pulse.edu';
    else if (roleName === 'DEPARTMENT_ADMIN' || roleName === 'ADMIN') email = 'admin@pulse.edu';

    return await login(email, 'Pulse@123');
  };

  return (
    <AuthContext.Provider value={{
      user,
      token,
      loading,
      isAuthenticated: !!user,
      role: user?.role,
      login,
      logout,
      quickLoginAs
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
