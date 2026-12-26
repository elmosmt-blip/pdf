import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import './workbench.css';

class WorkbenchErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error('[PCB Toolkit ErrorBoundary]', error, info);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-[#0d1117] text-[#eceae4] flex items-center justify-center p-6 font-mono">
          <div className="max-w-lg w-full bg-[#111820] border border-[#f44336]/50 rounded-xl p-5 flex flex-col gap-3">
            <div className="text-[#f44336] font-bold text-sm uppercase tracking-wider">
              Workbench Render Recovery
            </div>
            <div className="text-xs text-[#cbd5e1] break-words">
              {String(this.state.error?.message || this.state.error)}
            </div>
            <button
              type="button"
              onClick={() => this.setState({ error: null })}
              className="self-start px-3 py-1.5 rounded-lg bg-[#ddbb83] text-[#0d1117] font-bold text-xs cursor-pointer"
            >
              Recover Workbench
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <WorkbenchErrorBoundary>
      <App />
    </WorkbenchErrorBoundary>
  </React.StrictMode>
);

// Register Offline PWA Service Worker in production builds
if (import.meta.env.PROD && typeof window !== 'undefined' && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}
