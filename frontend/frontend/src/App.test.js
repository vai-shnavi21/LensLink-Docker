import { render, screen } from '@testing-library/react';
import App from './App';

test('renders the LensLink home page', () => {
  render(<App />);
  expect(screen.getByText(/AI Event Photo Sharing/i)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /plans/i })).toBeInTheDocument();
});
