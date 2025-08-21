import { render, screen } from '@testing-library/react';
import App from './App';

test('renders dashboard title', () => {
  render(<App />);
  const titleElement = screen.getByText(/Dashboard de Evidencias DNP/i);
  expect(titleElement).toBeInTheDocument();
});

test('renders filter controls', () => {
  render(<App />);
  const searchInput = screen.getByPlaceholderText(/Buscar en evidencias/i);
  expect(searchInput).toBeInTheDocument();
});

test('renders view mode controls', () => {
  render(<App />);
  const structureButton = screen.getByRole('button', { name: /estructura/i });
  const evidenceButton = screen.getByRole('button', { name: /evidencias/i });
  expect(structureButton).toBeInTheDocument();
  expect(evidenceButton).toBeInTheDocument();
});