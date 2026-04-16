import { Clock } from 'lucide-react'

export default function TimeFilter({ value, onChange, showVulnerabilityOption = false }) {
  return (
    <div className="flex items-center gap-2">
      <Clock size={16} className="text-neutral-tertiary" />
      <span className="ms-text-caption">Time Range:</span>
      <select
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="ms-input px-3 py-2 text-sm"
      >
        <option value={24}>Last 24 Hours</option>
        <option value={168}>Last 7 Days</option>
        <option value={720}>Last 30 Days</option>
        {showVulnerabilityOption && <option value={0}>All Time (Vulnerabilities)</option>}
      </select>
    </div>
  )
}
