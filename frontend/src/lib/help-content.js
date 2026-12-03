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
    body: "Orders with an unpaid balance, sorted by customer. Amount due is the order total minus recorded payments. Payment is due 30 days after the order date; days overdue counts from the due date to the As of date. Filter by customer or change the As of date, then Print / Preview.",
  },
  "inventory-disposition": {
    title: "Inventory disposition",
    body: "Units that left inventory per week, month or year: shipped to customers, written off as defective, or written off as spoilage. Receipts are not counted. Members see shipments for their own organization's orders; admins see all. Pick the grouping, dates and item, then Print / Preview.",
  },
  "shipment-reports": {
    title: "Shipment reports",
    body: "Orders ready to ship, shipments sent but not yet delivered, and lost or damaged shipments for a period. Use Print / Preview to print them.",
  },
  "customer-new": {
    title: "Add customer",
    body: "Enter the customer's contact details and addresses. Fields marked * are required. Status controls the order-size limit applied when orders are entered.",
  },
};

export const FIELD_HELP = {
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
    text: "Controls order-size limits: Preferred is unlimited, OK up to $3,000, Shaky up to $500.",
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
