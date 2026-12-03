import { format } from 'date-fns'

const TIME_ZONE = 'Asia/Dhaka' // venue time zone, same as the backend default

// the API sends money as strings like "1200.00"
export function money(value: string | number | null | undefined) {
  const number = Number(value ?? 0)
  return `৳${number.toLocaleString('en-BD', { maximumFractionDigits: 2 })}`
}

export function timeOf(iso: string) {
  return new Intl.DateTimeFormat('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    timeZone: TIME_ZONE,
  }).format(new Date(iso))
}

export function dayOf(iso: string) {
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: TIME_ZONE,
  }).format(new Date(iso))
}

// "18:00:00" -> "6:00 PM"
export function clock(value: string) {
  const [hour, minute] = value.split(':').map(Number)
  const date = new Date(2000, 0, 1, hour, minute)
  return format(date, 'h:mm a')
}

// "Open 24 hours" or "6:00 AM - 9:00 PM"
export function openingText(venue: { open_time: string; close_time: string; open_24_hours?: boolean }) {
  return venue.open_24_hours ? 'Open 24 hours' : `${clock(venue.open_time)} - ${clock(venue.close_time)}`
}

export function isoDate(date: Date) {
  return format(date, 'yyyy-MM-dd')
}

export const SPORT_LABEL: Record<string, string> = {
  football: 'Football',
  futsal: 'Futsal',
  cricket: 'Cricket',
  badminton: 'Badminton',
  tennis: 'Tennis',
  basketball: 'Basketball',
}

export function sportLabel(value: string) {
  return SPORT_LABEL[value] ?? value.charAt(0).toUpperCase() + value.slice(1)
}

// "5 min ago", "3 h ago", or the date for older messages
export function timeAgo(iso: string, now = Date.now()) {
  const minutes = Math.floor((now - new Date(iso).getTime()) / 60_000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  if (minutes < 60 * 24) return `${Math.floor(minutes / 60)} h ago`
  return dayOf(iso)
}
