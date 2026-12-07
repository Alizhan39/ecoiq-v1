import { describe, expect, it } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { VisualWisdomStudio, waterScenario } from './VisualWisdomStudio';

describe('Visual Wisdom Studio', () => {
  it('keeps ecological reserve and unmet demand distinct', () => {
    expect(waterScenario(100, 30, 90)).toEqual({ delivered: 70, unmet: 20, reserveDeficit: 0 });
    expect(waterScenario(10, 30, 90)).toEqual({ delivered: 0, unmet: 90, reserveDeficit: 20 });
    expect(() => waterScenario(NaN, 0, 1)).toThrow();
  });
  it('renders catalogs with explicit missing-data status', () => {
    render(<VisualWisdomStudio />);
    expect(screen.getAllByText('Data not connected')).toHaveLength(9);
    fireEvent.click(screen.getByRole('button', { name: 'Kazakhstan twin' }));
    expect(screen.getAllByText('Data not connected')).toHaveLength(24);
    fireEvent.click(screen.getByRole('button', { name: 'National capital' }));
    expect(screen.getAllByText('Data not connected')).toHaveLength(15);
    fireEvent.click(screen.getByRole('button', { name: 'Scientific labs' }));
    expect(screen.getAllByText('Data not connected')).toHaveLength(10);
  });
  it('changes research theme and scenario input', () => {
    render(<VisualWisdomStudio />);
    fireEvent.click(screen.getByRole('button', { name: 'Visual wisdom' }));
    fireEvent.click(screen.getByRole('button', { name: /Amanah/ }));
    expect(screen.getByText('Reference for research: 4:58. Review pending.')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Scenario studio' }));
    fireEvent.change(screen.getByRole('slider', { name: /Available water/ }), { target: { value: '20' } });
    expect(screen.getByText('90')).toBeTruthy();
    expect(screen.getByText('10')).toBeTruthy();
  });
});
