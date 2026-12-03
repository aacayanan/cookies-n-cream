// Contextual help content (GEN-021 screen level, GEN-022 field level).
//
// Keys are "<screen>.<field>". `required` drives the mandatory-field marker,
// so keep it in sync with the matching validate*Form function
// (help-content.test.js checks the customer form).
//
// This is a static registry for now. When help becomes editable by authorized
// users (GEN-019/020), this file becomes the default/fallback content and the
// API supplies overrides via getFieldHelp / getScreenHelp.

export const SCREEN_HELP = {
  customers: {
    title: "Customers",
    body: "Search and open customer records. Customer records are reused by orders, shipments, and trouble tickets. Use Print / Preview to print the current list.",
  },
  "customer-detail": {
    title: "Customer record",
    body: "Contact details, addresses, and related orders and tickets for one customer. Admins can edit or delete the record. Use Print / Preview to print it.",
  },
  "customer-edit": {
    title: "Edit customer",
    body: "Change the customer's details and save. Fields marked * are required. Changing status changes the order-size limit for new orders.",
  },
  reports: {
    title: "Reports",
    body: "Pick a report to open it. Each report has filters for showing just part of it, and Print / Preview prints exactly what is on screen.",
  },
  "outstanding-invoices": {
    title: "Outstanding invoices",
    body: "Orders with an unpaid balance, sorted by customer. Amount due is the order total minus recorded payments. Payment is due a set number of days after the order date (30 unless an admin changed it under Validation Settings); days overdue counts from the due date to the As of date. Filter by customer or change the As of date, then Print / Preview.",
  },
  "inventory-disposition": {
    title: "Inventory disposition",
    body: "Units that left inventory per week, month or year: shipped to customers, written off as defective, or written off as spoilage. Receipts are not counted. Members see shipments for their own organization's orders; admins see all. Pick the grouping, dates and item, then Print / Preview.",
  },
  "ticket-reports": {
    title: "Trouble ticket reports",
    body: "Open right now: tickets open or being worked, by priority and problem type. Problems by period: tickets reported per week, month or year, how many are closed, and the average days from reported to resolved. Average open per day: tickets open and being worked at the end of each day (UTC), from the status history, which is recorded from the day it was installed. Export all (CSV) downloads every ticket as a spreadsheet; to export only some, filter on the Trouble tickets page and use Export CSV there.",
  },
  "trouble-tickets": {
    title: "Trouble tickets",
    body: "All of your organization's trouble tickets, with filters for customer, problem type, status and reported or resolved dates. Open a ticket to view or edit it. Use Print / Preview to print the filtered list, or Export CSV to download it as a spreadsheet.",
  },
  "shipment-reports": {
    title: "Shipment reports",
    body: "Orders ready to ship, shipments sent but not yet delivered, and lost or damaged shipments for a period. Use Print / Preview to print them.",
  },
  orders: {
    title: "Orders",
    body: "All of your organization's orders, newest first. Open an order to see its lines, shipments and payments. Use Print / Preview to print the list.",
  },
  "order-new": {
    title: "New order",
    body: "Choose the customer, then add one line per item. Stock is reserved when the order is saved. Order totals are limited by customer status: Preferred has no limit, and admins set the OK and Shaky limits under Validation Settings. Fields marked * are required.",
  },
  "order-detail": {
    title: "Order",
    body: "Lines, totals, shipments and payments for one order. Admins can edit dates and notes, record payments, or cancel the order. Use Print / Preview to print it.",
  },
  "validation-settings": {
    title: "Validation settings",
    body: "Numbers the app checks against: the largest order an OK or Shaky customer may place (Preferred customers have no limit) and how many days after the order date an invoice is due. Admins can change a value or reset it to the default; the server checks every value and applies it to your organization only.",
  },
  "customer-new": {
    title: "Add customer",
    body: "Enter the customer's contact details and addresses. Fields marked * are required. Status controls the order-size limit applied when orders are entered.",
  },
};

export const FIELD_HELP = {
  "order.customer_id": {
    required: true,
    text: "The customer placing the order. It needs a complete shipping address; their status sets the order-size limit.",
  },
  "order.requested_shipping_type": {
    required: false,
    text: "How the customer wants it shipped, e.g. frozen or refrigerated.",
  },
  "order.requested_receipt_date": {
    required: false,
    text: "The date the customer wants to receive the order.",
  },
  "order.expected_ship_date": {
    required: false,
    text: "When you expect the order to leave the warehouse.",
  },
  "order.notes": {
    required: false,
    text: "Internal notes about this order.",
  },
  "order.line_item": {
    required: true,
    text: "The inventory item (flavor and container size). Each item can appear on only one line.",
  },
  "order.line_qty": {
    required: true,
    text: "How many units to order. It must be more than zero and is reserved from available stock.",
  },
  "order.received_on": {
    required: true,
    text: "The date the payment was received.",
  },
  "order.amount": {
    required: true,
    text: "The amount received, in dollars.",
  },
  "customer.name": {
    required: true,
    text: "Legal or trading name of the customer. Shown on orders, invoices, and shipping labels.",
  },
  "customer.email": {
    required: false,
    text: "Contact email for order confirmations and invoices. Must be a valid address if provided.",
  },
  "customer.phone": {
    required: false,
    text: "Main contact phone number, any format.",
  },
  "customer.status": {
    required: true,
    text: "Controls order-size limits: Preferred is unlimited; OK and Shaky have the limits set under Validation Settings (by default $3,000 and $500).",
  },
  "customer.address_line_1": {
    required: true,
    text: "Street address where orders are shipped.",
  },
  "customer.address_line_2": {
    required: false,
    text: "Suite, unit, or attention line.",
  },
  "customer.city": { required: false, text: "Shipping city." },
  "customer.state": {
    required: false,
    text: "Two-letter state abbreviation, e.g. WA. Press Alt+↓ (or F4) to pick from the list.",
  },
  "customer.postal_code": {
    required: false,
    text: "ZIP or postal code for the shipping address.",
  },
  "customer.region_id": {
    required: false,
    text: "Shipping region for this address. It decides which shipping options apply to the destination.",
  },
  "customer.billing_line_1": {
    required: true,
    text: "Street address invoices are sent to. Required only when billing differs from shipping.",
  },
  "customer.billing_line_2": {
    required: false,
    text: "Suite, unit, or attention line for invoices.",
  },
  "customer.billing_city": { required: false, text: "Billing city." },
  "customer.billing_state": {
    required: false,
    text: "Two-letter state abbreviation for billing. Press Alt+↓ (or F4) to pick from the list.",
  },
  "customer.billing_postal": {
    required: false,
    text: "ZIP or postal code for the billing address.",
  },
  "customer.notes": {
    required: false,
    text: "Internal notes only. Not shown to the customer or printed on invoices.",
  },
};

export function getFieldHelp(key) {
  return FIELD_HELP[key] ?? null;
}

export function getScreenHelp(key) {
  return SCREEN_HELP[key] ?? null;
}
