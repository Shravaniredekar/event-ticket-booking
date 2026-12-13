export function rupeesToPaise(rupees) {
  const num = Number(rupees);
  if (!Number.isFinite(num) || num < 0) {
    return 0;
  }
  return Math.round(num * 100);
}

export function paiseToRupeesText(paise) {
  const value = Number(paise || 0) / 100;
  return `Rs. ${value.toFixed(2)}`;
}

export function isBookDisabled(event, now = new Date()) {
  if (!event) return true;
  if (Number(event.seats_available) <= 0) return true;
  const startsAt = new Date(event.starts_at);
  return startsAt.getTime() <= now.getTime();
}

export function canCancelBooking(booking, now = new Date()) {
  if (!booking) return false;
  if (booking.status !== 'confirmed') return false;
  if (!booking.event_starts_at) return false;
  const startsAt = new Date(booking.event_starts_at);
  return startsAt.getTime() > now.getTime();
}

export function localDateTimeToUtcIso(localDateTimeValue) {
  if (!localDateTimeValue) return '';
  const parsed = new Date(localDateTimeValue);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toISOString();
}

export function utcIsoToLocalInput(isoString) {
  if (!isoString) return '';
  const d = new Date(isoString);
  if (Number.isNaN(d.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
