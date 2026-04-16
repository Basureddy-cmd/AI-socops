import Badge from './Badge';

export const getSeverityTone = (severity) => {
  const map = {
    Critical: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
    High: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
    Medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    Low: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  };
  return map[severity] || 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200';
};

export const getStatusTone = (status) => {
  const map = {
    New: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
    Investigating: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
    Containment: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
    Resolved: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    FalsePositive: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200',
    Closed: 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400',
    assigned: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
    investigating: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    resolved: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    ignored: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
    false_positive: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
  };
  return map[status] || map[String(status || '').toLowerCase()] || 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
};

export function SeverityBadge({ severity, size = 'sm' }) {
  return <Badge className={getSeverityTone(severity)} size={size}>{severity || 'N/A'}</Badge>;
}

export function StatusBadge({ status, size = 'sm' }) {
  return <Badge className={getStatusTone(status)} size={size}>{status || 'N/A'}</Badge>;
}

export function WorkspaceHeader({ title, subtitle, right }) {
  return (
    <div className="flex items-end justify-between gap-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-gray-900 dark:text-white">{title}</h1>
        {subtitle ? (
          <p className="mt-0.5 text-xs leading-snug text-gray-500 dark:text-gray-400 max-w-2xl">{subtitle}</p>
        ) : null}
      </div>
      {right ? <div className="flex flex-wrap items-center gap-2">{right}</div> : null}
    </div>
  );
}
