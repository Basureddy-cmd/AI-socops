export default function MetricCard({ title, value, icon: Icon, trend, color = 'blue', subtitle }) {
  const colorClasses = {
    blue: 'bg-primary/10 text-primary',
    green: 'bg-success/10 text-success',
    yellow: 'bg-warning/10 text-warning',
    red: 'bg-danger/10 text-danger',
    purple: 'bg-ms-purple/10 text-ms-purple',
    orange: 'bg-ms-orange/10 text-ms-orange',
  }

  // Handle both number and object trend formats
  const getTrendValue = () => {
    if (!trend) return null;
    if (typeof trend === 'number') return trend;
    if (typeof trend === 'object' && trend.value !== undefined) return trend.value;
    return null;
  };

  const getTrendColor = () => {
    if (!trend) return '';
    if (typeof trend === 'number') return trend > 0 ? 'text-success' : 'text-danger';
    if (typeof trend === 'object') return trend.isPositive ? 'text-success' : 'text-danger';
    return '';
  };

  const trendValue = getTrendValue();

  return (
    <div className="ms-card p-5 ms-reveal">
      <div className="flex items-center justify-between mb-4">
        <div className={`p-3 rounded-ms ${colorClasses[color]}`}>
          {Icon && <Icon size={22} />}
        </div>
        {trendValue !== null && (
          <span className={`text-sm font-semibold ${getTrendColor()}`}>
            {trendValue > 0 ? '+' : ''}{trendValue}%
          </span>
        )}
      </div>
      <div>
        <p className="ms-text-caption mb-1">{title}</p>
        <p className="text-2xl font-semibold text-white">{value}</p>
        {subtitle && <p className="ms-text-caption mt-1">{subtitle}</p>}
      </div>
    </div>
  )
}
