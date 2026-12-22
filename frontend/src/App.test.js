import { render } from '@testing-library/react';
import App from './App';

// Smoke test: with no saved session the app renders the login form.
test('renders the login form when signed out', () => {
  localStorage.clear();
  const { container } = render(<App />);
  expect(container.querySelector('input[type="password"]')).toBeInTheDocument();
});
