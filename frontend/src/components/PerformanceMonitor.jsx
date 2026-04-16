import React, { useEffect, useState, useCallback } from 'react';

const PerformanceMonitor = ({ children }) => {
  const [metrics, setMetrics] = useState({
    renderTime: 0,
    memoryUsage: 0,
    componentCount: 0,
    errorCount: 0,
  });

  const [startTime, setStartTime] = useState(Date.now());

  // Performance measurement
  const measurePerformance = useCallback(() => {
    const endTime = Date.now();
    const renderTime = endTime - startTime;

    // Memory usage (if available)
    const memoryUsage = performance.memory ? {
      used: Math.round(performance.memory.usedJSHeapSize / 1048576), // MB
      total: Math.round(performance.memory.totalJSHeapSize / 1048576), // MB
      limit: Math.round(performance.memory.jsHeapSizeLimit / 1048576), // MB
    } : null;

    // Component count (rough estimate)
    const componentCount = document.querySelectorAll('[data-react-component]').length;

    setMetrics(prev => ({
      ...prev,
      renderTime,
      memoryUsage: memoryUsage?.used || 0,
      componentCount,
    }));

    setStartTime(Date.now());
  }, [startTime]);

  // Error tracking
  const handleError = useCallback((error, errorInfo) => {
    setMetrics(prev => ({
      ...prev,
      errorCount: prev.errorCount + 1,
    }));
    
    // Log performance data with error
    console.error('Performance metrics at error:', {
      ...metrics,
      error: error.toString(),
      errorInfo,
    });
  }, [metrics]);

  useEffect(() => {
    // Set up performance observer
    const observer = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (entry.entryType === 'measure') {
          console.log(`Performance: ${entry.name} took ${entry.duration}ms`);
        }
      }
    });

    try {
      observer.observe({ entryTypes: ['measure'] });
    } catch (e) {
      console.warn('Performance observer not supported:', e);
    }

    return () => {
      observer.disconnect();
    };
  }, []);

  // Performance warnings
  const getPerformanceStatus = () => {
    const { renderTime, memoryUsage, errorCount } = metrics;
    
    if (renderTime > 1000) {
      return { status: 'warning', message: 'Slow render detected' };
    }
    
    if (memoryUsage > 100) {
      return { status: 'warning', message: 'High memory usage' };
    }
    
    if (errorCount > 5) {
      return { status: 'error', message: 'Multiple errors detected' };
    }
    
    return { status: 'ok', message: 'Performance is good' };
  };

  const performanceStatus = getPerformanceStatus();

  // Only show in development
  if (process.env.NODE_ENV !== 'development') {
    return children;
  }

  return (
    <ErrorBoundary onError={handleError}>
      <div data-react-component="PerformanceMonitor">
        {/* Performance overlay for development */}
        <div className="fixed top-4 right-4 z-50 bg-black/80 text-white p-3 rounded-lg text-xs max-w-xs">
          <div className="font-semibold mb-2">Performance Monitor</div>
          
          <div className="space-y-1">
            <div>Render: {metrics.renderTime}ms</div>
            {metrics.memoryUsage > 0 && (
              <div>Memory: {metrics.memoryUsage}MB</div>
            )}
            <div>Components: {metrics.componentCount}</div>
            <div>Errors: {metrics.errorCount}</div>
          </div>
          
          <div className={`mt-2 pt-2 border-t border-white/20 ${
            performanceStatus.status === 'error' ? 'text-red-400' :
            performanceStatus.status === 'warning' ? 'text-yellow-400' : 'text-green-400'
          }`}>
            {performanceStatus.message}
          </div>
        </div>

        {/* Main content with performance tracking */}
        <div onLoad={measurePerformance}>
          {children}
        </div>
      </div>
    </ErrorBoundary>
  );
};

export default PerformanceMonitor;
