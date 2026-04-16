// Custom dark-themed tooltip for all charts
export const darkTooltipStyle = {
  contentStyle: {
    backgroundColor: '#1e293b',
    border: '1px solid #374151',
    borderRadius: '8px',
    padding: '8px 12px',
    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.3)'
  },
  labelStyle: {
    color: '#f1f5f9',
    fontWeight: '600',
    marginBottom: '4px'
  },
  itemStyle: {
    color: '#e2e8f0'
  },
  cursor: {
    fill: 'rgba(148, 163, 184, 0.1)'
  }
}

// Custom Tooltip Component for more control
export default function CustomTooltip({ active, payload, label, labelFormatter, valueFormatter }) {
  if (!active || !payload || !payload.length) return null

  return (
    <div className="bg-gray-800 border border-gray-700 rounded-lg p-3 shadow-xl">
      {label && (
        <p className="text-gray-300 font-semibold mb-2 text-sm">
          {labelFormatter ? labelFormatter(label) : label}
        </p>
      )}
      <div className="space-y-1">
        {payload.map((entry, index) => (
          <div key={index} className="flex items-center justify-between gap-4 text-sm">
            <div className="flex items-center gap-2">
              <div
                className="w-3 h-3 rounded-sm"
                style={{ backgroundColor: entry.color }}
              />
              <span className="text-gray-400">{entry.name}:</span>
            </div>
            <span className="text-white font-semibold">
              {valueFormatter ? valueFormatter(entry.value) : entry.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
