import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Sidebar } from '@/components/navigation/Sidebar';

describe('Sidebar P1 MVP scope freeze', () => {
  it('renders at most 6 navigation items and hides Tier 3 modules', () => {
    render(
      <MemoryRouter>
        <Sidebar />
      </MemoryRouter>
    );

    const navItems = screen.getAllByTestId('sidebar-nav-item');
    expect(navItems.length).toBeLessThanOrEqual(6);

    expect(screen.queryByText(/Psychometric DNA/i)).toBeNull();
    expect(screen.queryByText(/Community Hub/i)).toBeNull();
    expect(screen.queryByText(/P2P Matchmaker/i)).toBeNull();
    expect(screen.queryByText(/Cognitive Load/i)).toBeNull();
  });
});
