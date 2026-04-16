import React from 'react';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    this.setState({ error, errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-red-50 dark:bg-red-900/20">
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-8 max-w-2xl mx-4">
            <div className="text-center">
              <div className="text-red-600 dark:text-red-400 text-6xl mb-4">⚠️</div>
              <h1 className="text-2xl font-bold text-red-900 dark:text-red-100 mb-4">
                Something went wrong
              </h1>
              <p className="text-gray-600 dark:text-gray-400 mb-6">
                The application encountered an unexpected error. Please refresh the page or contact support.
              </p>
              <div className="bg-gray-100 dark:bg-gray-700 rounded p-4 text-left mb-6">
                <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">Error Details:</h3>
                <pre className="text-sm text-gray-800 dark:text-gray-200 overflow-auto">
                  {this.state.error && this.state.error.toString()}
                </pre>
              </div>
              <div className="flex gap-4 justify-center">
                <button
                  onClick={() => window.location.reload()}
                  className="case-toolbar-btn-primary"
                >
                  Refresh Page
                </button>
                <button
                  onClick={() => this.setState({ hasError: false, error: null, errorInfo: null })}
                  className="case-toolbar-btn"
                >
                  Try Again
                </button>
              </div>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
