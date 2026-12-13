import { useEffect, useState } from 'react';
import { localDateTimeToUtcIso, rupeesToPaise, utcIsoToLocalInput } from '../utils/bookingRules';

const EMPTY_FORM = {
  event_code: '',
  name: '',
  venue: '',
  category: 'concert',
  starts_at_local: '',
  ticket_price_rupees: '',
  seats_available: '',
};

export default function AdminEventModal({ editingEvent, onClose, onSave }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (editingEvent) {
      setForm({
        event_code: editingEvent.event_code || '',
        name: editingEvent.name || '',
        venue: editingEvent.venue || '',
        category: editingEvent.category || 'concert',
        starts_at_local: utcIsoToLocalInput(editingEvent.starts_at),
        ticket_price_rupees: String((Number(editingEvent.ticket_price_paise) || 0) / 100),
        seats_available: String(editingEvent.seats_available ?? 0),
      });
    } else {
      setForm(EMPTY_FORM);
    }
    setError('');
  }, [editingEvent]);

  function updateField(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    const startsAtIso = localDateTimeToUtcIso(form.starts_at_local);
    if (!startsAtIso) {
      setError('Please enter a valid date and time.');
      return;
    }

    const payload = {
      event_code: form.event_code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category.trim(),
      starts_at: startsAtIso,
      ticket_price_paise: rupeesToPaise(form.ticket_price_rupees),
      seats_available: Number(form.seats_available),
    };

    setSaving(true);
    try {
      await onSave(payload, editingEvent?.id);
      onClose();
    } catch (err) {
      setError(err.message || 'Could not save event.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-900">
            {editingEvent ? 'Edit Event' : 'Create New Event'}
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="text-sm text-slate-500 hover:text-slate-800"
          >
            Close
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Event Code</label>
            <input
              type="text"
              required
              value={form.event_code}
              onChange={(e) => updateField('event_code', e.target.value)}
              placeholder="EVT-101"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Category</label>
            <select
              value={form.category}
              onChange={(e) => updateField('category', e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">Event Name</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => updateField('name', e.target.value)}
              placeholder="Kolhapur Music Festival"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">Venue</label>
            <input
              type="text"
              required
              value={form.venue}
              onChange={(e) => updateField('venue', e.target.value)}
              placeholder="Shahu Stadium"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Date & Time (Local)
            </label>
            <input
              type="datetime-local"
              required
              value={form.starts_at_local}
              onChange={(e) => updateField('starts_at_local', e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Price (Rs.)</label>
            <input
              type="number"
              min="0"
              step="0.01"
              required
              value={form.ticket_price_rupees}
              onChange={(e) => updateField('ticket_price_rupees', e.target.value)}
              placeholder="500"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Seats Available</label>
            <input
              type="number"
              min="0"
              step="1"
              required
              value={form.seats_available}
              onChange={(e) => updateField('seats_available', e.target.value)}
              placeholder="100"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="mt-2 flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {saving ? 'Saving...' : editingEvent ? 'Save Changes' : 'Create Event'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
