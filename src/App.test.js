import { render, screen } from '@testing-library/react';
import App from './App';

test('renders main application title', () => {
  render(<App />);
  const titleElement = screen.getByRole('heading', { name: /Sistema de Evaluación Organizacional/i });
  expect(titleElement).toBeInTheDocument();
});

test('renders progress indicator', () => {
  render(<App />);
  const progressElement = screen.getByText(/0% Completado/i);
  expect(progressElement).toBeInTheDocument();
});

test('renders section navigation', () => {
  render(<App />);
  const navigationElement = screen.getByText(/Sección 1: Información General/i);
  expect(navigationElement).toBeInTheDocument();
});