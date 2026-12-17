import { Component, type ReactNode } from 'react';

export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <div className="error-box" role="alert">
          The interface failed to render this view: {this.state.error.message}. <a href="#/">Return to New test</a>.
        </div>
      );
    }
    return this.props.children;
  }
}
