# CAMHOTEL — Feature Overview

A complete hotel/guesthouse management system covering everything from the public booking
website to daily front-desk operations, payments, housekeeping, and reporting.

---

## 1. Public Website

- **Home page** showcasing featured room types with photos, descriptions, and nightly
  rates (in USD).
- **Room listing page** — every room type, its amenities, maximum occupancy, and price,
  each with a "Book now" button.
- **Online booking form** — guests choose dates, room type(s), and number of guests. The
  system automatically finds and assigns an available room; if none are free for the
  requested dates it tells the guest immediately instead of accepting an impossible
  booking.
- **Book multiple rooms in one reservation** — e.g. a family booking two rooms for the
  same trip checks out once and gets a single invoice covering both.
- Clean, modern, mobile-friendly design (works on phones, tablets, and desktops).

## 2. Guest Self-Service Portal

Guests can create their own account to avoid re-entering their details every visit:

- **Register / log in** at a dedicated guest portal, separate from the staff system.
- **View booking history** — every past and upcoming reservation in one place.
- **View reservation details** — rooms, dates, invoice, and payment status.
- **Cancel a pending or confirmed reservation** themselves, without calling the front desk.

## 3. Front Desk / Staff Dashboard

A modern, professional staff control panel (AdminLTE-style admin dashboard), accessible
after staff login:

- **At-a-glance dashboard**: current occupancy rate, rooms occupied vs. total, today's
  check-ins, and today's check-outs.
- **Room status overview**: how many rooms are Available, Occupied, Cleaning, or under
  Maintenance right now.
- **Revenue charts** (last 14 days and last 6 months), visible to Managers and Admins.
- Sidebar navigation to every module: Dashboard, Bookings, Calendar, Guests,
  Housekeeping, Reports, and (for Admins) the full back-office admin panel.

## 4. Bookings & Reservations

- **Searchable, filterable booking list** — filter by status (Pending, Confirmed,
  Checked-in, Checked-out, Cancelled) or search by guest name, phone, or room number.
- **14-day room availability calendar** — a visual grid of every room against upcoming
  dates, showing at a glance which rooms are booked and by whom.
- **Walk-in booking creation** at the front desk — staff can book one or several rooms at
  once for a guest standing at the counter, with existing guests recognized automatically
  by phone number so their details don't need retyping.
- **Full booking lifecycle**: Pending → Confirmed → Checked-in → Checked-out, with a
  Cancel option at any point before check-in. Each stage updates the room's status
  automatically (e.g. checking a guest in marks the room Occupied).
- **Double-booking is impossible** — enforced both in the application and at the database
  level, so the same room can never be assigned to two overlapping stays, even under
  heavy concurrent use.
- Checkout is blocked if the guest's invoice isn't fully paid, preventing accidental
  free stays.

## 5. Guest Directory

- **Search guests** by name, phone number, ID number, or email.
- **Guest profile page** showing contact details, ID/passport info, nationality, and a
  full history of every booking they've ever made.

## 6. Rooms & Pricing

- **Room types** (Single, Double, Deluxe, Suite by default, fully customizable) with
  photos, descriptions, amenities, maximum occupancy, and nightly rates in both **USD
  and Cambodian Riel (KHR)**.
- **Individual rooms** tracked by number, floor, and live status (Available, Occupied,
  Cleaning, Maintenance).
- **Seasonal / weekend rate plans** — set a different price for a room type over a date
  range (e.g. a Khmer New Year surcharge, a weekday discount), with a priority system
  so overlapping plans resolve predictably. Invoices automatically use the correct rate
  for each night of a stay.

## 7. Payments & Invoicing

- **Automatic invoice generation** the moment a reservation is made, correctly totaling
  every room and night at the right rate.
- **Cash payments**, recorded on the spot by staff.
- **Bakong KHQR payments** — Cambodia's national QR payment standard (National Bank of
  Cambodia). The guest scans a generated QR code with their banking app; the payment
  screen shows a live "waiting for payment" status and confirms automatically the moment
  it clears, with no staff action needed.
- **Multi-currency support** (USD and KHR) throughout invoicing and payment.
- **Printable receipts** once an invoice is fully paid.
- **Refunds**, restricted to Managers/Admins (or any staff member specifically granted
  refund rights) — reverses a payment and updates the invoice balance accordingly.
- Every invoice tracks amount paid, balance due, and status (Unpaid, Pending, Paid,
  Failed, Cancelled) automatically as payments come in.

## 8. Housekeeping & Maintenance

- **Automatic cleaning tasks** — the moment a guest checks out, a cleaning task is
  created for that room and the room is marked "Cleaning." The room only becomes
  bookable again once housekeeping marks the task done.
- **Housekeeping board** — a single screen listing every open cleaning task and every
  open maintenance ticket, with one-click "Mark clean" and "Resolve" actions.
- **Maintenance ticket reporting** — any staff member can flag a room issue (with a
  priority: Low/Medium/High/Urgent) directly from the housekeeping board. The room is
  immediately taken out of service (Maintenance status) so it can't be booked by mistake,
  and is automatically routed through a cleaning pass before it's marked available again.

## 9. Reports

- **Date-range bookings & revenue report** — pick any "from" and "to" date to see every
  booking in that window plus total revenue (shown separately in USD and KHR).
- **Export to Excel** (.xlsx) — full booking detail, ready for further analysis or
  bookkeeping.
- **Export to PDF** — a formatted, print-ready report for records or sharing.
- Restricted to Managers and Admins, keeping financial detail away from general staff
  accounts.

## 10. Staff Roles & Permissions

Three built-in roles, each unlocking more of the system:

| Role | Can do |
|---|---|
| **Receptionist** | Create/manage bookings, check guests in/out, take payments, handle housekeeping & maintenance |
| **Manager** | Everything a Receptionist can do, plus revenue charts, the Reports module, and issuing refunds |
| **Admin** | Everything a Manager can do, plus full access to the back-office admin panel |

Beyond the three roles, individual staff can also be granted a single specific
permission — for example, letting one trusted receptionist issue refunds without making
them a full Manager — without changing anything else about their access.

## 11. Back-Office Admin Panel

A full, professional data-management console (for Admins) covering every part of the
system: rooms, rate plans, guests, reservations, bookings, invoices, payments,
housekeeping tasks, maintenance tickets, and staff accounts — with search, filtering,
and bulk actions on every list.

- **Full change history** on every important record (rooms, bookings, invoices,
  payments, guests, rate plans, housekeeping tasks, maintenance tickets) — who changed
  what, and when, browsable per record. Useful for audits and resolving disputes.

## 12. Security & Reliability

- Staff and guest logins are **completely separate systems** — a guest account can never
  accidentally gain staff access, and vice versa.
- Passwords are never stored in plain text.
- Role-based access control on every page, not just hidden menu items — a receptionist
  who tries to open a Manager-only page directly is blocked, not just kept from seeing
  the link.
- Automated test suite (43 tests and growing) covering the business-critical logic:
  booking overlap prevention, correct invoice totals under seasonal pricing, payment and
  refund status transitions, permission enforcement, and the housekeeping room-status
  lifecycle — run before any change ships.

## 13. Look & Feel

- Public site: warm, modern, hotel-branded design in the CAMHOTEL green and gold color
  scheme.
- Staff panel and admin panel: a clean, professional AdminLTE-based dashboard layout
  familiar to anyone who has used a modern back-office system — sidebar navigation,
  card-based layouts, colored status badges, and stat widgets.
- Fully responsive — usable on a front-desk PC, a tablet at the counter, or a phone.

---

*This document describes functionality as currently built. Bakong KHQR payments require
a developer token from the National Bank of Cambodia to go live (see the setup notes in
`README.md`); everything else works out of the box.*
