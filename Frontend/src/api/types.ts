// Short names for the types generated from the backend (npm run gen:api).
import type { components } from './schema'

type Schemas = components['schemas']

export type User = Schemas['UserResponse']
export type Venue = Schemas['VenueResponse']
export type SettingItem = Schemas['SettingResponse']
export type VenuePolicy = Schemas['VenuePolicyResponse']
export type Court = Schemas['CourtResponse']
export type PriceRule = Schemas['PriceRuleResponse']
export type Slot = Schemas['SlotResponse']
export type Quote = Schemas['QuoteResponse']
export type Booking = Schemas['BookingResponse']
export type Invoice = Schemas['InvoiceResponse']
export type AppNotification = Schemas['NotificationResponse']
export type ContactMessage = Schemas['ContactResponse']
export type Payment = Schemas['PaymentResponse']
export type MyRefund = Schemas['MyRefundResponse']
export type MyRefundSummary = Schemas['MyRefundSummary']
export type Refund = Schemas['RefundResponse']
export type Checkout = Schemas['CheckoutResponse']
export type ChatReply = Schemas['ChatResponse']
export type Membership = Schemas['MembershipResponse']
export type Overview = Schemas['Overview']
export type RevenueReport = Schemas['RevenueReport']
export type BookingReport = Schemas['BookingReport']
export type CourtSummary = Schemas['CourtSummary']
export type PaymentStatistics = Schemas['PaymentStatistics']
export type RecentActivities = Schemas['RecentActivities']
export type DailyReport = Schemas['DailyReport']

export type BookingStatus = Schemas['BookingStatus']
export type PaymentStatus = Schemas['PaymentStatus']
export type SportType = Schemas['SportType']
export type UserRole = Schemas['UserRole']

export interface Page<T> {
  items: T[]
  total: number
  page: number
  size: number
}
