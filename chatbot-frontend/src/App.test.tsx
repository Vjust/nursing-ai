import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from './App';

beforeAll(() => {
  window.HTMLElement.prototype.scrollIntoView = jest.fn();
  jest.spyOn(console, 'error').mockImplementation(() => {});
});

// Basic render test
test('renders the chat layout', () => {
  render(<App />);
  // Check for sidebar, input, or any static text
  expect(screen.getByText((content) => content.includes('Nurse Policy'))).toBeInTheDocument();
});

// Sidebar toggle test
test('toggles sidebar', () => {
  render(<App />);
  const toggleButton = screen.getByLabelText(/toggle sidebar/i);
  fireEvent.click(toggleButton);
  // You may need to check for a class or aria attribute change
  // Example:
  // expect(screen.getByTestId('sidebar')).toHaveClass('collapsed');
});

// Message send test (mock fetch)
test('sends a message and receives a response', async () => {
  global.fetch = jest.fn(() =>
    Promise.resolve({
      json: () => Promise.resolve({ response: 'Hello!', sources: [] }),
    })
  ) as jest.Mock;

  render(<App />);
  const input = screen.getByPlaceholderText(/Type your question/i);
  fireEvent.change(input, { target: { value: 'Hi' } });
  fireEvent.submit(input.closest('form')!);

  await waitFor(() => {
    expect(screen.getByText(/hello/i)).toBeInTheDocument();
  });
  // screen.debug() use this to print the DOM for debugging if needed
});
