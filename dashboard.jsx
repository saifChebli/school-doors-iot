import React, { useState, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { Lock, Unlock, AlertCircle, LogOut, Settings, Users, Activity, Clock, CheckCircle, XCircle, RefreshCw } from 'lucide-react';

const API_BASE = 'http://localhost:5000/api/v1';

export default function DoorControlDashboard() {
  // State
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(false);
  const [doors, setDoors] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [systemStatus, setSystemStatus] = useState(null);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [selectedDoor, setSelectedDoor] = useState(null);
  const [unlockDuration, setUnlockDuration] = useState(30);

  // Auth
  useEffect(() => {
    if (token) {
      loadDashboardData();
    }
  }, [token]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setLoginError('');

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: loginEmail, password: loginPassword })
      });

      const data = await res.json();

      if (!res.ok) {
        setLoginError(data.error || 'Login failed');
        return;
      }

      localStorage.setItem('token', data.access_token);
      setToken(data.access_token);
      setUser(data);
      setLoginEmail('');
      setLoginPassword('');
    } catch (error) {
      setLoginError('Network error: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setDoors([]);
    setTeachers([]);
    setLogs([]);
  };

  const loadDashboardData = async () => {
    if (!token) return;

    try {
      // Load doors
      const doorsRes = await fetch(`${API_BASE}/doors`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (doorsRes.ok) {
        setDoors(await doorsRes.json());
      }

      // Load system status
      const statusRes = await fetch(`${API_BASE}/system/status`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (statusRes.ok) {
        setSystemStatus(await statusRes.json());
      }

      // Load access logs
      const logsRes = await fetch(`${API_BASE}/logs/access?days=7&limit=20`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (logsRes.ok) {
        setLogs(await logsRes.json());
      }

      // Load teachers
      const teachersRes = await fetch(`${API_BASE}/teachers`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (teachersRes.ok) {
        setTeachers(await teachersRes.json());
      }
    } catch (error) {
      console.error('Error loading data:', error);
    }
  };

  const controlDoor = async (doorId, action) => {
    if (!token) return;

    setLoading(true);
    try {
      const endpoint = action === 'lock' ? 'lock' : 'unlock';
      const res = await fetch(`${API_BASE}/doors/${doorId}/${endpoint}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ 
          reason: action === 'unlock' ? 'Admin control' : 'Admin lock',
          duration: action === 'unlock' ? unlockDuration : undefined
        })
      });

      if (res.ok) {
        await loadDashboardData();
      }
    } catch (error) {
      console.error('Error controlling door:', error);
    } finally {
      setLoading(false);
    }
  };

  // Login screen
  if (!token) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center p-4">
        <div className="w-full max-w-md">
          <div className="bg-slate-800 rounded-2xl shadow-2xl border border-slate-700 p-8">
            <div className="flex justify-center mb-8">
              <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-xl flex items-center justify-center">
                <Lock className="w-8 h-8 text-white" />
              </div>
            </div>

            <h1 className="text-3xl font-bold text-white text-center mb-2">
              Door Control
            </h1>
            <p className="text-slate-400 text-center mb-8">
              School Access Management System
            </p>

            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-slate-300 text-sm font-medium mb-2">
                  Email
                </label>
                <input
                  type="email"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  placeholder="admin@school.com"
                  className="w-full bg-slate-700 border border-slate-600 text-white rounded-lg px-4 py-2 focus:outline-none focus:border-blue-500"
                  required
                />
              </div>

              <div>
                <label className="block text-slate-300 text-sm font-medium mb-2">
                  Password
                </label>
                <input
                  type="password"
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-slate-700 border border-slate-600 text-white rounded-lg px-4 py-2 focus:outline-none focus:border-blue-500"
                  required
                />
              </div>

              {loginError && (
                <div className="bg-red-900/20 border border-red-700 text-red-400 px-4 py-2 rounded-lg flex items-center gap-2">
                  <AlertCircle className="w-4 h-4" />
                  {loginError}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white font-semibold py-2 rounded-lg transition-all disabled:opacity-50"
              >
                {loading ? 'Signing in...' : 'Sign In'}
              </button>
            </form>

            <p className="text-slate-400 text-xs text-center mt-6">
              Demo: admin@school.com / admin123
            </p>
          </div>
        </div>
      </div>
    );
  }

  // Dashboard
  return (
    <div className="min-h-screen bg-slate-900">
      {/* Header */}
      <header className="bg-slate-800 border-b border-slate-700 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-lg flex items-center justify-center">
              <Lock className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Door Control</h1>
              <p className="text-xs text-slate-400">School Management</p>
            </div>
          </div>

          <div className="flex items-center gap-6">
            <div className="text-right">
              <p className="text-sm font-medium text-white">{user?.email}</p>
              <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 hover:bg-slate-700 rounded-lg transition-colors"
            >
              <LogOut className="w-5 h-5 text-slate-300" />
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="max-w-7xl mx-auto px-6 flex gap-8 border-t border-slate-700">
          {['dashboard', 'doors', 'teachers', 'logs'].map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-1 py-4 font-medium text-sm transition-colors border-b-2 ${
                activeTab === tab
                  ? 'text-blue-400 border-blue-400'
                  : 'text-slate-400 border-transparent hover:text-slate-300'
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Dashboard Tab */}
        {activeTab === 'dashboard' && (
          <div className="space-y-8">
            {/* Status Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-slate-400 text-sm mb-1">Total Doors</p>
                    <p className="text-3xl font-bold text-white">{doors.length}</p>
                  </div>
                  <div className="w-12 h-12 bg-blue-900/30 rounded-lg flex items-center justify-center">
                    <Lock className="w-6 h-6 text-blue-400" />
                  </div>
                </div>
              </div>

              <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-slate-400 text-sm mb-1">Locked Doors</p>
                    <p className="text-3xl font-bold text-white">{doors.filter(d => d.status === 'locked').length}</p>
                  </div>
                  <div className="w-12 h-12 bg-green-900/30 rounded-lg flex items-center justify-center">
                    <CheckCircle className="w-6 h-6 text-green-400" />
                  </div>
                </div>
              </div>

              <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-slate-400 text-sm mb-1">Active Teachers</p>
                    <p className="text-3xl font-bold text-white">{teachers.filter(t => t.status === 'active').length}</p>
                  </div>
                  <div className="w-12 h-12 bg-purple-900/30 rounded-lg flex items-center justify-center">
                    <Users className="w-6 h-6 text-purple-400" />
                  </div>
                </div>
              </div>

              <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-slate-400 text-sm mb-1">System Status</p>
                    <p className="text-3xl font-bold text-white">OK</p>
                  </div>
                  <div className="w-12 h-12 bg-green-900/30 rounded-lg flex items-center justify-center">
                    <Activity className="w-6 h-6 text-green-400" />
                  </div>
                </div>
              </div>
            </div>

            {/* Recent Activity */}
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
              <h2 className="text-lg font-bold text-white mb-4">Recent Access Activity</h2>
              <div className="space-y-3 max-h-80 overflow-y-auto">
                {logs.slice(0, 10).map(log => (
                  <div key={log.id} className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg">
                    <div className="flex items-center gap-3">
                      {log.status === 'granted' ? (
                        <CheckCircle className="w-5 h-5 text-green-400" />
                      ) : (
                        <XCircle className="w-5 h-5 text-red-400" />
                      )}
                      <div>
                        <p className="text-white font-medium">{log.teacher_name}</p>
                        <p className="text-xs text-slate-400">{log.door_name}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-300 capitalize">{log.status}</p>
                      <p className="text-xs text-slate-400">{new Date(log.timestamp).toLocaleTimeString()}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Doors Tab */}
        {activeTab === 'doors' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {doors.map(door => (
              <div key={door.id} className="bg-slate-800 border border-slate-700 rounded-xl p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-bold text-white">{door.name}</h3>
                    <p className="text-sm text-slate-400">{door.location}</p>
                  </div>
                  <div className={`px-3 py-1 rounded-full text-xs font-semibold ${
                    door.status === 'locked'
                      ? 'bg-green-900/30 text-green-400'
                      : 'bg-red-900/30 text-red-400'
                  }`}>
                    {door.status.toUpperCase()}
                  </div>
                </div>

                <div className="bg-slate-700/50 rounded-lg p-4 mb-4">
                  <p className="text-xs text-slate-400 mb-2">Sensor Status</p>
                  <p className="text-sm font-medium text-white capitalize">{door.sensor_status}</p>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => controlDoor(door.id, 'unlock')}
                    disabled={door.status === 'unlocked' || loading}
                    className="flex-1 bg-green-600 hover:bg-green-700 disabled:bg-slate-700 disabled:text-slate-500 text-white font-medium py-2 rounded-lg transition-colors flex items-center justify-center gap-2"
                  >
                    <Unlock className="w-4 h-4" />
                    Unlock
                  </button>
                  <button
                    onClick={() => controlDoor(door.id, 'lock')}
                    disabled={door.status === 'locked' || loading}
                    className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-700 disabled:text-slate-500 text-white font-medium py-2 rounded-lg transition-colors flex items-center justify-center gap-2"
                  >
                    <Lock className="w-4 h-4" />
                    Lock
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Teachers Tab */}
        {activeTab === 'teachers' && (
          <div className="bg-slate-800 border border-slate-700 rounded-xl overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-slate-700 bg-slate-700/50">
                    <th className="px-6 py-4 text-left text-sm font-semibold text-white">Name</th>
                    <th className="px-6 py-4 text-left text-sm font-semibold text-white">Email</th>
                    <th className="px-6 py-4 text-left text-sm font-semibold text-white">Badge</th>
                    <th className="px-6 py-4 text-left text-sm font-semibold text-white">Status</th>
                    <th className="px-6 py-4 text-left text-sm font-semibold text-white">Access Doors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-700">
                  {teachers.map(teacher => (
                    <tr key={teacher.id} className="hover:bg-slate-700/30 transition-colors">
                      <td className="px-6 py-4 text-white">{teacher.name}</td>
                      <td className="px-6 py-4 text-slate-400">{teacher.email}</td>
                      <td className="px-6 py-4 text-slate-400">{teacher.badge_id || 'N/A'}</td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-semibold ${
                          teacher.status === 'active'
                            ? 'bg-green-900/30 text-green-400'
                            : 'bg-red-900/30 text-red-400'
                        }`}>
                          {teacher.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-slate-400">{teacher.access_doors.length} door(s)</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Logs Tab */}
        {activeTab === 'logs' && (
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-bold text-white">Access Logs</h2>
              <button
                onClick={loadDashboardData}
                className="p-2 hover:bg-slate-700 rounded-lg transition-colors"
              >
                <RefreshCw className="w-5 h-5 text-slate-300" />
              </button>
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {logs.map(log => (
                <div key={log.id} className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg text-sm">
                  <div className="flex items-center gap-3 flex-1">
                    {log.status === 'granted' ? (
                      <CheckCircle className="w-5 h-5 text-green-400 flex-shrink-0" />
                    ) : (
                      <XCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
                    )}
                    <div className="flex-1 min-w-0">
                      <p className="text-white truncate">{log.teacher_name}</p>
                      <p className="text-xs text-slate-400">{log.door_name}</p>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0 ml-2">
                    <p className="text-xs text-slate-400">{new Date(log.timestamp).toLocaleString()}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
