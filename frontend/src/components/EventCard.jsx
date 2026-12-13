import { useState } from 'react';
import { isBookDisabled, paiseToRupeesText } from '../utils/bookingRules';

export default function EventCard({
  event,
  now = new Date(),
  isAdmin = false,
  onBook,
  onEdit,
  onDelete,
  onAddSeats,
}) {
  const [tickets, setTickets] = useState(1);
  const [seatsToAdd, setSeatsToAdd] = useState(10);
  const [busy, setBusy] = useState(false);

  const disabled = isBookDisabled(event, now);
  const maxSeats = Math.max(1, Number(event.seats_available) || 1);

  async function handleBookClick() {
    if (disabled || busy) return;
    setBusy(true);
    try {
      await onBook(event.id, Number(tickets));
      setTickets(1);
    } finally {
      setBusy(false);
    }
  }

  async function handleAddSeatsSubmit(e) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      await onAddSeats(event.id, Number(seatsToAdd));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div>
        <div className="mb-2 flex items-center justify-between gap-2">
          <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium uppercase tracking-wide text-indigo-700">
            {event.category}
          </span>
          <span className="font-mono text-xs text-slate-500">{event.event_code}</span>
        </div>

        <h3 className="text-lg font-semibold text-slate-900">{event.name}</h3>
        <p className="mt-1 text-sm text-slate-600">{event.venue}</p>
        <p className="mt-1 text-xs text-slate-500">
          {new Date(event.starts_at).toLocaleString()}
        </p>

        <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-sm">
          <span className="font-semibold text-slate-900">
            {paiseToRupeesText(event.ticket_price_paise)}
          </span>
          <span
            className={`font-medium ${
              event.seats_available > 0 ? 'text-emerald-700' : 'text-red-600'
            }`}
          >
            {event.seats_available > 0 ? `${event.seats_available} seats left` : 'Sold out'}
          </span>
        </div>
      </div>

      <div className="mt-4 space-y-3">
        <div className="flex items-center gap-2">
          <input
            type="number"
            min={1}
            max={maxSeats}
            disabled={disabled || busy}
            value={tickets}
            onChange={(e) => setTickets(e.target.value)}
            aria-label={`Ticket count for ${event.name}`}
            className="w-20 rounded-lg border border-slate-300 px-2.5 py-2 text-sm disabled:bg-slate-100"
          />
          <button
            type="button"
            disabled={disabled || busy}
            onClick={handleBookClick}
            className="flex-1 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            Book
          </button>
        </div>

        {isAdmin && (
          <div className="space-y-2 border-t border-slate-100 pt-3">
            <form onSubmit={handleAddSeatsSubmit} className="flex items-center gap-2">
              <input
                type="number"
                min={1}
                value={seatsToAdd}
                onChange={(e) => setSeatsToAdd(e.target.value)}
                aria-label={`Seats to add for ${event.name}`}
                className="w-20 rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
              />
              <button
                type="submit"
                disabled={busy}
                className="flex-1 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                + Add Seats
              </button>
            </form>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onEdit && onEdit(event)}
                className="flex-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100"
              >
                Edit
              </button>
              <button
                type="button"
                onClick={() => onDelete && onDelete(event.id)}
                className="flex-1 rounded-lg border border-red-300 bg-red-50 px-2.5 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100"
              >
                Delete
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
