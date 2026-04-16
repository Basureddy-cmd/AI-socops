export function SkeletonCard() {
  return (
    <div className="bg-dark-light border border-gray-700 rounded-lg p-6 animate-pulse">
      <div className="h-4 bg-gray-700 rounded w-1/3 mb-4"></div>
      <div className="h-8 bg-gray-700 rounded w-1/2 mb-2"></div>
      <div className="h-3 bg-gray-700 rounded w-2/3"></div>
    </div>
  )
}

export function SkeletonMetricCard() {
  return (
    <div className="bg-dark-light border border-gray-700 rounded-lg p-6 animate-pulse">
      <div className="flex items-center justify-between mb-4">
        <div className="h-4 bg-gray-700 rounded w-1/2"></div>
        <div className="w-10 h-10 bg-gray-700 rounded-lg"></div>
      </div>
      <div className="h-8 bg-gray-700 rounded w-1/3 mb-2"></div>
      <div className="h-3 bg-gray-700 rounded w-2/3"></div>
    </div>
  )
}

export function SkeletonChart() {
  return (
    <div className="bg-dark-light border border-gray-700 rounded-lg p-6 animate-pulse">
      <div className="h-4 bg-gray-700 rounded w-1/3 mb-6"></div>
      <div className="h-64 bg-gray-700 rounded"></div>
    </div>
  )
}

export function SkeletonTable() {
  return (
    <div className="bg-dark-light border border-gray-700 rounded-lg p-6 animate-pulse">
      <div className="h-4 bg-gray-700 rounded w-1/4 mb-6"></div>
      <div className="space-y-3">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="flex gap-4">
            <div className="h-4 bg-gray-700 rounded flex-1"></div>
            <div className="h-4 bg-gray-700 rounded flex-1"></div>
            <div className="h-4 bg-gray-700 rounded flex-1"></div>
          </div>
        ))}
      </div>
    </div>
  )
}

export function SkeletonPage() {
  return (
    <div className="space-y-6">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-700 rounded w-1/3 mb-2"></div>
        <div className="h-4 bg-gray-700 rounded w-1/2"></div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {[...Array(4)].map((_, i) => (
          <SkeletonMetricCard key={i} />
        ))}
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SkeletonChart />
        <SkeletonChart />
      </div>
      
      <SkeletonTable />
    </div>
  )
}
