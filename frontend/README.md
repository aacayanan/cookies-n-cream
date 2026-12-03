# Cookies-n-Cream / ICE TRACK

ICE CREAM TRACK;project for managing customer orders, inventory, shipment tracking, and trouble tickets.

## Current Stack

- Frontend: React + Vite
- Language: JavaScript
- Routing: React Router
- Backend: Flask (Python), `backend/app.py`
- Database: locally-hosted PostgreSQL via Docker Compose

The wired pages include login/accept-invite, admin invitation management, the
Customers module (list with wildcard search, create, view/edit, delete), the
Orders module (list, multi-line entry with live stock checks, detail with
fulfillment, payment recording, edit and cancel), and the Shipments module
(list with filters, create, detail with the activity history, the shipment
reports, and admin shipping settings).
Data pages call the API through `src/lib/api.js`; customer data access and
form mapping live in `src/lib/customers-api.js`, order data access lives in
`src/lib/orders-api.js`, and the shipment data access lives in
`src/lib/shipments-api.js` and `src/lib/shipping-catalog-api.js`.

## Before Start

1. Node.js

Make sure Node.js is installed.

Node.js includes npm.

Check with:

```bash
node -v
npm -v
