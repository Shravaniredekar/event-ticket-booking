import { useCallback, useEffect, useState } from 'react';
import { api, loadStoredAuth, saveStoredAuth } from './api/client';
import { localDateTimeToUtcIso, rupeesToPaise } from './utils/bookingRules';
import AuthForm from './components/AuthForm';
import EventCard from './components/EventCard';
import BookingRow from './components/BookingRow';
import AdminEventModal from './components/AdminEventModal';

const EMPTY_FILTERS = {
  name: '',
  venue: '',
  category: '',
  date_from: '',
  date_to: '',
  min_price_rupees: '',
  max_price_rupees: '',
};

export default function App() {
  const [auth, setAuth] = useState(() => loadStoredAuth());
  const [tab, setTab] = useState('events');
  const [events, setEvents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [bannerError, setBannerError] = useState('');
  const [bannerSuccess, setBannerSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);

  const token = auth?.token || '';
  const isAdmin = auth?.user?.role === 'admin';

  const handleLogout = useCallback(() => {
    saveStoredAuth(null);
    setAuth(null);
    setEvents([]);
    setBookings([]);
    setBannerError('');
    setBannerSuccess('');
  }, []);

  const fetchUpcomingEvents = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setBannerError('');
    try {
      const list = await api.listEvents(token);
      setEvents(list);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
      } else {
        setBannerError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }, [token, handleLogout]);

  const fetchBookings = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setBannerError('');
    try {
      const list = await api.myBookings(token);
      setBookings(list);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
      } else {
        setBannerError(err.message);
      }
    } finally {
      setLoading(false);
    }
  }, [token, handleLogout]);

  useEffect(() => {
    if (!token) return;
    if (tab === 'events') {
      fetchUpcomingEvents();
    } else {
      fetchBookings();
    }
  }, [token, tab, fetchUpcomingEvents, fetchBookings]);

  async function handleAuth(mode, email, password) {
    const res =
      mode === 'login'
        ? await api.login(email, password)
        : await api.register(email, password);
    const nextAuth = {
      token: res.access_token,
      user: res.user,
    };
    saveStoredAuth(nextAuth);
    setAuth(nextAuth);
    setBannerError('');
    setBannerSuccess('');
  }

  async function handleSearchSubmit(e) {
    e.preventDefault();
    setBannerError('');
    setBannerSuccess('');
    setLoading(true);
    try {
      const query = {
        name: filters.name,
        venue: filters.venue,
        category: filters.category,
        date_from: filters.date_from ? localDateTimeToUtcIso(filters.date_from) : '',
        date_to: filters.date_to ? localDateTimeToUtcIso(filters.date_to) : '',
        min_price_paise:
          filters.min_price_rupees !== '' ? rupeesToPaise(filters.min_price_rupees) : '',
        max_price_paise:
          filters.max_price_rupees !== '' ? rupeesToPaise(filters.max_price_rupees) : '',
      };
      const hasAnyFilter = Object.values(query).some((v) => String(v).trim() !== '');
      const list = hasAnyFilter
        ? await api.searchEvents(token, query)
        : await api.listEvents(token);
      setEvents(list);
    } catch (err) {
      setBannerError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleResetFilters() {
    setFilters(EMPTY_FILTERS);
    fetchUpcomingEvents();
  }

  async function handleBook(eventId, tickets) {
    setBannerError('');
    setBannerSuccess('');
    try {
      await api.bookEvent(token, eventId, tickets);
      setBannerSuccess('Tickets booked successfully.');
      await fetchUpcomingEvents();
    } catch (err) {
      setBannerError(err.message);
    }
  }

  async function handleCancelBooking(bookingId) {
    setBannerError('');
    setBannerSuccess('');
    try {
      await api.cancelBooking(token, bookingId);
      setBannerSuccess('Booking cancelled and seats restored.');
      await fetchBookings();
    } catch (err) {
      setBannerError(err.message);
    }
  }

  async function handleSaveEvent(payload, eventId) {
    if (eventId) {
      await api.updateEvent(token, eventId, payload);
      setBannerSuccess('Event updated.');
    } else {
      await api.createEvent(token, payload);
      setBannerSuccess('Event created.');
    }
    await fetchUpcomingEvents();
  }

  async function handleDeleteEvent(eventId) {
    setBannerError('');
    setBannerSuccess('');
    try {
      await api.deleteEvent(token, eventId);
      setBannerSuccess('Event deleted.');
      await fetchUpcomingEvents();
    } catch (err) {
      setBannerError(err.message);
    }
  }

  async function handleAddSeats(eventId, seats) {
    setBannerError('');
    setBannerSuccess('');
    try {
      await api.addSeats(token, eventId, seats);
      setBannerSuccess(`Added ${seats} seats.`);
      await fetchUpcomingEvents();
    } catch (err) {
      setBannerError(err.message);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4">
          <div className="flex items-center gap-3">
            <span className="text-lg font-bold tracking-tight text-indigo-600">
              EventBox
            </span>
            {auth && (
              <nav className="ml-4 flex gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setTab('events');
                    setBannerError('');
                    setBannerSuccess('');
                  }}
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium ${
                    tab === 'events'
                      ? 'bg-indigo-50 text-indigo-700'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  Upcoming Events
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setTab('bookings');
                    setBannerError('');
                    setBannerSuccess('');
                  }}
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium ${
                    tab === 'bookings'
                      ? 'bg-indigo-50 text-indigo-700'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  My Bookings
                </button>
              </nav>
            )}
          </div>

          {auth && (
            <div className="flex items-center gap-3 text-sm">
              <span className="text-slate-600">{auth.user.email}</span>
              {isAdmin && (
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                  Admin
                </span>
              )}
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                Logout
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {!auth ? (
          <AuthForm onSuccess={handleAuth} />
        ) : (
          <>
            {bannerError && (
              <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {bannerError}
              </div>
            )}

            {bannerSuccess && (
              <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
                {bannerSuccess}
              </div>
            )}

            {tab === 'events' ? (
              <section>
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
                  {isAdmin && (
                    <button
                      type="button"
                      onClick={() => {
                        setEditingEvent(null);
                        setModalOpen(true);
                      }}
                      className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                    >
                      + Create Event
                    </button>
                  )}
                </div>

                <form
                  onSubmit={handleSearchSubmit}
                  className="mb-6 grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-2 lg:grid-cols-4"
                >
                  <input
                    type="text"
                    placeholder="Event name"
                    value={filters.name}
                    onChange={(e) => setFilters({ ...filters, name: e.target.value })}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    placeholder="Venue"
                    value={filters.venue}
                    onChange={(e) => setFilters({ ...filters, venue: e.target.value })}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <select
                    value={filters.category}
                    onChange={(e) => setFilters({ ...filters, category: e.target.value })}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="">All Categories</option>
                    <option value="concert">Concert</option>
                    <option value="conference">Conference</option>
                    <option value="sports">Sports</option>
                    <option value="theatre">Theatre</option>
                  </select>
                  <div className="flex gap-2">
                    <input
                      type="number"
                      min="0"
                      placeholder="Min Rs."
                      value={filters.min_price_rupees}
                      onChange={(e) =>
                        setFilters({ ...filters, min_price_rupees: e.target.value })
                      }
                      className="w-1/2 rounded-lg border border-slate-300 px-2.5 py-2 text-sm"
                    />
                    <input
                      type="number"
                      min="0"
                      placeholder="Max Rs."
                      value={filters.max_price_rupees}
                      onChange={(e) =>
                        setFilters({ ...filters, max_price_rupees: e.target.value })
                      }
                      className="w-1/2 rounded-lg border border-slate-300 px-2.5 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-500">From</label>
                    <input
                      type="datetime-local"
                      value={filters.date_from}
                      onChange={(e) => setFilters({ ...filters, date_from: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-500">To</label>
                    <input
                      type="datetime-local"
                      value={filters.date_to}
                      onChange={(e) => setFilters({ ...filters, date_to: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div className="flex items-end gap-2 sm:col-span-2">
                    <button
                      type="submit"
                      className="flex-1 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
                    >
                      Search & Filter
                    </button>
                    <button
                      type="button"
                      onClick={handleResetFilters}
                      className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
                    >
                      Reset
                    </button>
                  </div>
                </form>

                {loading ? (
                  <p className="text-sm text-slate-500">Loading events...</p>
                ) : events.length === 0 ? (
                  <p className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
                    No matching upcoming events found.
                  </p>
                ) : (
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {events.map((ev) => (
                      <EventCard
                        key={ev.id}
                        event={ev}
                        isAdmin={isAdmin}
                        onBook={handleBook}
                        onEdit={(item) => {
                          setEditingEvent(item);
                          setModalOpen(true);
                        }}
                        onDelete={handleDeleteEvent}
                        onAddSeats={handleAddSeats}
                      />
                    ))}
                  </div>
                )}
              </section>
            ) : (
              <section>
                <h1 className="mb-4 text-2xl font-bold text-slate-900">My Bookings</h1>
                {loading ? (
                  <p className="text-sm text-slate-500">Loading your bookings...</p>
                ) : bookings.length === 0 ? (
                  <p className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
                    You have no bookings yet.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {bookings.map((b) => (
                      <BookingRow
                        key={b.id}
                        booking={b}
                        onCancel={handleCancelBooking}
                      />
                    ))}
                  </div>
                )}
              </section>
            )}
          </>
        )}
      </main>

      {modalOpen && (
        <AdminEventModal
          editingEvent={editingEvent}
          onClose={() => {
            setModalOpen(false);
            setEditingEvent(null);
          }}
          onSave={handleSaveEvent}
        />
      )}
    </div>
  );
}
