import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { rupeesToPaise, canCancelBooking, isBookDisabled } from '../utils/bookingRules';
import EventCard from '../components/EventCard';
import BookingRow from '../components/BookingRow';

describe('rupeesToPaise', () => {
  it('converts rupee values to integer paise cleanly without float rounding errors', () => {
    expect(rupeesToPaise(1)).toBe(100);
    expect(rupeesToPaise(250)).toBe(25000);
    expect(rupeesToPaise(199.99)).toBe(19999);
    expect(rupeesToPaise(0)).toBe(0);
  });
});

describe('isBookDisabled and EventCard Book button', () => {
  it('disables booking when an event has zero seats or has already started', () => {
    const now = new Date('2026-12-13T12:00:00Z');
    const pastEvent = {
      id: 1,
      event_code: 'PAST-1',
      name: 'Past Event',
      venue: 'Hall A',
      category: 'concert',
      starts_at: '2026-12-13T10:00:00Z',
      ticket_price_paise: 50000,
      seats_available: 10,
    };
    const soldOutEvent = {
      id: 2,
      event_code: 'SOLD-1',
      name: 'Sold Out Event',
      venue: 'Hall B',
      category: 'sports',
      starts_at: '2026-12-20T18:00:00Z',
      ticket_price_paise: 30000,
      seats_available: 0,
    };
    const openEvent = {
      id: 3,
      event_code: 'OPEN-1',
      name: 'Open Event',
      venue: 'Hall C',
      category: 'theatre',
      starts_at: '2026-12-20T18:00:00Z',
      ticket_price_paise: 25000,
      seats_available: 8,
    };

    expect(isBookDisabled(pastEvent, now)).toBe(true);
    expect(isBookDisabled(soldOutEvent, now)).toBe(true);
    expect(isBookDisabled(openEvent, now)).toBe(false);

    render(<EventCard event={soldOutEvent} now={now} onBook={() => {}} />);
    expect(screen.getByRole('button', { name: /book/i })).toBeDisabled();

    render(<EventCard event={pastEvent} now={now} onBook={() => {}} />);
    const buttons = screen.getAllByRole('button', { name: /book/i });
    expect(buttons[1]).toBeDisabled();
  });
});

describe('canCancelBooking and BookingRow Cancel visibility', () => {
  it('shows Cancel only when booking is confirmed and event has not started', () => {
    const now = new Date('2026-12-13T12:00:00Z');
    const cancellable = {
      id: 10,
      event_name: 'Upcoming Gala',
      event_starts_at: '2026-12-15T18:00:00Z',
      tickets: 2,
      total_price_paise: 50000,
      status: 'confirmed',
    };
    const alreadyCancelled = {
      id: 11,
      event_name: 'Cancelled Show',
      event_starts_at: '2026-12-15T18:00:00Z',
      tickets: 1,
      total_price_paise: 25000,
      status: 'cancelled',
    };
    const startedEventBooking = {
      id: 12,
      event_name: 'Started Event',
      event_starts_at: '2026-12-13T11:00:00Z',
      tickets: 1,
      total_price_paise: 25000,
      status: 'confirmed',
    };

    expect(canCancelBooking(cancellable, now)).toBe(true);
    expect(canCancelBooking(alreadyCancelled, now)).toBe(false);
    expect(canCancelBooking(startedEventBooking, now)).toBe(false);

    render(<BookingRow booking={cancellable} now={now} onCancel={() => {}} />);
    expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();

    render(<BookingRow booking={startedEventBooking} now={now} onCancel={() => {}} />);
    expect(screen.queryAllByRole('button', { name: /cancel/i })).toHaveLength(1);
  });
});
