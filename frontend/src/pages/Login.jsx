import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ShieldCheck, LockKeyhole, Mail } from 'lucide-react';
import { loginWithCredentials } from '../utils/auth';

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    const result = loginWithCredentials(email, password);
    if (!result.success) {
      setError(result.error || 'Login failed');
      setSubmitting(false);
      return;
    }
    const target = location.state?.from?.pathname || '/alerts';
    navigate(target, { replace: true });
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#131313] text-white flex items-center justify-center p-6">
      <div className="pointer-events-none absolute inset-0">
        <div className="login-orb login-orb-a" />
        <div className="login-orb login-orb-b" />
        <div className="login-grid" />
      </div>

      <div className="relative w-full max-w-md border border-white/10 bg-[#1c1c1c]/90 backdrop-blur rounded-xl shadow-2xl p-6">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 rounded-lg bg-purple-600/25 border border-purple-400/40">
            <ShieldCheck size={20} className="text-purple-300" />
          </div>
          <div>
            <h1 className="text-xl font-semibold">SOC Intelligence Platform</h1>
            <p className="text-xs text-gray-300">Secure analyst access</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block">
            <span className="text-xs text-gray-300 mb-1 inline-flex items-center gap-1"><Mail size={13} /> Email</span>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@fidelistech.com"
              className="w-full h-10 px-3 rounded-md bg-[#111] border border-gray-700 focus:outline-none focus:border-purple-500"
              required
            />
          </label>

          <label className="block">
            <span className="text-xs text-gray-300 mb-1 inline-flex items-center gap-1"><LockKeyhole size={13} /> Password</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              className="w-full h-10 px-3 rounded-md bg-[#111] border border-gray-700 focus:outline-none focus:border-purple-500"
              required
            />
          </label>

          {error ? <p className="text-xs text-red-300">{error}</p> : null}

          <button type="submit" disabled={submitting} className="w-full h-10 rounded-md bg-purple-600 hover:bg-purple-500 transition-colors font-medium disabled:opacity-60">
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <p className="mt-4 text-[11px] text-gray-400">
          Demo default password for configured users: <span className="text-gray-200 font-mono">soc@123</span>
        </p>
      </div>
    </div>
  );
}
