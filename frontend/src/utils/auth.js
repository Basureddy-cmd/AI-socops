const AUTH_KEY = 'soc.auth.user';

export const DEFAULT_USERS = [
  {
    id: 'analyst1',
    name: 'Nanda kumar',
    email: 'nanda.kumar@fidelistech.com',
    role: 'Analyst',
    level: 'L1',
    password: 'soc@123',
  },
  {
    id: 'analyst2',
    name: 'Chetan Naik',
    email: 'chetan.n@fidelistech.com',
    role: 'Analyst',
    level: 'L2',
    password: 'soc@123',
  },
  {
    id: 'analyst3',
    name: 'Basavara Halli',
    email: 'basavaraj.h@fidelistech.com',
    role: 'Analyst',
    level: 'L3',
    password: 'soc@123',
  },
  {
    id: 'admin1',
    name: 'Administrator',
    email: 'basuredddy2020@gmail.com',
    role: 'Administrator',
    level: 'Admin',
    password: 'soc@123',
  },
];

export const getCurrentUser = () => {
  try {
    const raw = localStorage.getItem(AUTH_KEY);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (_) {
    return null;
  }
};

export const isAuthenticated = () => Boolean(getCurrentUser());

export const loginWithCredentials = (email, password) => {
  const normalized = (email || '').trim().toLowerCase();
  const match = DEFAULT_USERS.find(
    (u) => u.email.toLowerCase() === normalized && u.password === password
  );
  if (!match) return { success: false, error: 'Invalid email or password' };

  const sessionUser = {
    id: match.id,
    name: match.name,
    email: match.email,
    role: match.role,
    level: match.level,
  };
  localStorage.setItem(AUTH_KEY, JSON.stringify(sessionUser));
  localStorage.setItem('soc.currentAnalyst', match.id);
  localStorage.setItem('currentAnalyst', match.id);
  localStorage.setItem('username', match.id);
  return { success: true, user: sessionUser };
};

export const logout = () => {
  localStorage.removeItem(AUTH_KEY);
  localStorage.removeItem('soc.currentAnalyst');
  localStorage.removeItem('currentAnalyst');
  localStorage.removeItem('username');
};
