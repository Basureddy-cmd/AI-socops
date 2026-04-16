export default function Card({ title, children, action, subtitle, compact = false, bodyClassName = '' }) {
  const paddingClass = compact ? 'p-3' : 'p-6';
  return (
    <div className="ms-card">
      {title && (
        <div className="px-6 py-4 border-b border-neutral-primary flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-white">{title}</h3>
            {subtitle && <p className="ms-text-caption mt-1">{subtitle}</p>}
          </div>
          {action}
        </div>
      )}
      <div className={`${paddingClass} ${bodyClassName}`.trim()}>
        {children}
      </div>
    </div>
  )
}
