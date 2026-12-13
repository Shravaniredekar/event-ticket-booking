import { useState } from 'react';
import { canCancelBooking, paiseToRupeesText } from '../utils/bookingRules';

export default function BookingRow({ booking, now = new Date(), onCancel }) {
  const [busy, setBusy] = useState(false);
  const cancellable = canCancelBooking(booking, now);

  async function handleCancel() {
    if (!cancellable || busy) return;
    setBusy(true);
    try {
      await onCancel(booking.id);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:flex-row sm:items-center">
      <div>
        <div className="flex items-center gap-2">
          <h3 className="font-semibold text-slate-900">
            {booking.event_name || `Event #${booking.event_id}`}
          </h3>
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
              booking.status === 'confirmed'
                ? 'bg-emerald-50 text-emerald-700'
                : 'bg-slate-100 text-slate-600'
            }`}
          >
            {booking.status}
          </span>
        </div>

        <p className="mt-1 text-xs text-slate-500">
          Starts: {booking.event_starts_at ? new Date(booking.event_starts_at).toLocaleString() : 'N/A'}
        </p>
        <p className="mt-1 text-sm text-slate-700">
          {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} - Total:{' '}
          <span className="font-semibold">{paiseToRupeesText(booking.total_price_paise)}</span>
        </p>
      </div>

      {cancellable && (
        <button
          type="button"
          disabled={busy}
          onClick={handleCancel}
          className="rounded-lg border border-red-300 bg-red-50 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-100 disabled:opacity-50"
        >
          {busy ? 'Cancelling...' : 'Cancel'}
        </button>
      )}
    </div>
  );
}
