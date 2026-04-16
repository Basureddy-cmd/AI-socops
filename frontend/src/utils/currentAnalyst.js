export const getCurrentAnalyst = () => {
  try {
    const stored =
      localStorage.getItem('soc.currentAnalyst') ||
      localStorage.getItem('currentAnalyst') ||
      localStorage.getItem('username');
    if (stored && stored.trim()) return stored.trim();
  } catch (_) {
    // ignore storage errors
  }
  return 'analyst';
};
