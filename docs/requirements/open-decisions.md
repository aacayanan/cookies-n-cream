# Open Requirements Decisions

This brief prepares DEC-005, DEC-006, DEC-008, and DEC-009 for project-owner confirmation. It does not approve or change any requirement.

## DEC-005 — Wildcard search syntax

### Question

What wildcard syntax should customer-name search support?

### Affected tickets

- [Issue #16 — Customers module](https://github.com/aacayanan/cookies-n-cream/issues/16)
- Requirements: GEN-014 and REQ-005

### Source requirement

Issue #16 requires customer searches to support “wildcard name searches with documented syntax.” Its acceptance criteria use an example where `O%-Bri` matches a pattern, but the issue does not define whether `%`, `*`, `?`, or another symbol is the official syntax.

Source: [Issue #16](https://github.com/aacayanan/cookies-n-cream/issues/16).

### Options and consequences

| Option | Consequences |
|---|---|
| Use SQL-style `%` for any sequence and `_` for one character | Closely matches SQL `LIKE` behavior, but user-entered `%` and `_` must be escaped when literal matching is intended. |
| Use glob-style `*` for any sequence and `?` for one character | More familiar in file-search interfaces, but requires translation to a database pattern before querying. |
| Support both syntaxes | More flexible for users, but increases documentation, escaping, testing, and ambiguity. |

The requirements support wildcard searching but do not, in the original issue, select one syntax.

### Current evidence requiring confirmation

The current decision log records this question as **DEC-020**, not DEC-005, and documents `*` as any sequence and `?` as one character. It also records that the search is translated to a parameterized case-insensitive database query.

Source: [`meeting-notes/DECISIONS.md`, DEC-020](../../meeting-notes/DECISIONS.md).

The numbering and approval status therefore need owner confirmation: should the existing DEC-020 entry be accepted as the answer to the DEC-005 question, or should DEC-005 remain/reopen as a separate decision?

### Needed answer and blocked work

The project owner must confirm the official syntax and decision number.

Customer search implementation can proceed only with a documented syntax. Customer CRUD, validation, customer display, and reuse of customer records in orders can proceed independently of the exact wildcard symbols.

---

## DEC-006 — Product units, cases, and price basis

### Question

For a product identified by flavor and container size, what does an order quantity represent, how does it relate to inventory, and is the price per unit or per case?

### Affected tickets

- [Issue #17 — Order entry](https://github.com/aacayanan/cookies-n-cream/issues/17)
- Inventory work in C1/C3
- Requirements: ORD-003, ORD-006, ORD-008–ORD-010, INV-001–INV-003

### Source requirement

Issue #17 requires multi-line orders containing flavor, container size, and **cases**, with line costs and server-calculated totals. It also requires inventory availability checks and reservations.

Source: [Issue #17](https://github.com/aacayanan/cookies-n-cream/issues/17).

The current C1 decision/schema notes explicitly state that no `cases` column, unit-conversion column, or price-basis column was added because DEC-006 remains open.

Source: [`meeting-notes/DECISIONS.md`, DEC-018](../../meeting-notes/DECISIONS.md); [`backend/db/init/02_20261202_c1_schema_expansion.sql`](../../backend/db/init/02_20261202_c1_schema_expansion.sql).

### Options and consequences

| Option | Consequences |
|---|---|
| Treat cases as the stored and reserved quantity | Simplifies inventory and reservation logic, but cannot represent individual units separately from cases. |
| Store individual units and convert ordered cases using a product-specific case size | Supports unit-level inventory, but requires a case-to-unit conversion rule and validation for every product. |
| Store both cases and units with an explicit conversion | Preserves both business views, but requires synchronization rules and additional data validation. |
| Price per case | Directly matches the wording of issue #17, but requires the system to treat a case as the commercial pricing unit. |
| Price per individual unit | Allows unit-level pricing, but requires conversion when the user enters cases and may create rounding or display questions. |
| Permit product-specific pricing basis | More flexible, but requires each product to declare whether its price is per case or per unit. |

The requirements establish that cases appear in order entry, but they do not establish the storage unit, conversion factor, or price basis.

### Needed answer and blocked work

The project owner must confirm:

1. Whether inventory and reservations are measured in cases, individual units, or both.
2. Whether a case has a fixed product-specific unit conversion.
3. Whether prices are per case, per unit, or product-specific.

Order-entry schema, reservation calculations, inventory availability checks, and total calculations are blocked from finalizing these details. Customer data, order screens, non-price validation, and the general order workflow can proceed without selecting the final unit model.

---

## DEC-008 — Shortage and backorder behavior

### Question

What should happen when an order requests more product than is currently available?

### Affected tickets

- [Issue #17 — Order entry](https://github.com/aacayanan/cookies-n-cream/issues/17)
- [Issue #18 — Shipment tracking](https://github.com/aacayanan/cookies-n-cream/issues/18)
- Potentially the shortage/trouble-ticket work in C5
- Requirements: ORD-008, ORD-009, ORD-010, ORD-011, INV-002, INV-003

### Source requirement

Issue #17 requires the system to:

- Check inventory availability during order entry.
- Show available quantity and the expected replenishment date when there is a shortage.
- Reserve the requested quantity when it is available.
- Support a user-requested trouble ticket when an order cannot be taken.

Source: [Issue #17](https://github.com/aacayanan/cookies-n-cream/issues/17).

The current C1 decision records `quantity_available` as on-hand quantity minus committed quantity and states that committed stock may not exceed on-hand stock. It explicitly leaves relaxing that rule for backorders as DEC-008.

Source: [`meeting-notes/DECISIONS.md`, DEC-018](../../meeting-notes/DECISIONS.md).

### Options and consequences

| Option | Consequences |
|---|---|
| Reject or stop the order when requested quantity exceeds available quantity | Preserves the non-negative availability rule and avoids promising unavailable stock. The user can see available quantity and the planned-receipt ETA, and may request a trouble ticket. |
| Allow a backorder | Requires the system to represent demand exceeding current stock, define how committed/available quantities behave, and prevent shipment before stock exists. |
| Allow only the available quantity and leave the remainder unreserved | Supports partial fulfillment, but requires the order to represent a remaining quantity and define whether the remainder is automatically backordered or requires user action. |

The requirements explicitly support refusing or not accepting an unavailable order and displaying replenishment information. They identify backorders as an unresolved alternative but do not define partial-order behavior.

### Needed answer and blocked work

The project owner must decide whether shortages are rejected, backordered, or partially accepted.

Reservation invariants and the order-shortage workflow cannot be finalized until this is answered. Shipment creation for quantities already reserved, inventory receipt tracking, and display of planned-receipt dates can proceed independently. Any automatic backorder or partial-shipment behavior must wait for the decision.

---

## DEC-009 — Payment-date milestone for shipment retention

### Question

Which payment milestone should control the payment side of shipment retention, and what date should be recorded when payment is partial or completed?

### Affected tickets

- [Issue #17 — Order entry](https://github.com/aacayanan/cookies-n-cream/issues/17)
- [Issue #18 — Shipment tracking](https://github.com/aacayanan/cookies-n-cream/issues/18)
- Follow-up work under issue #17, including payment-date recording
- Requirements: ORD-015, ORD-016, SHP-011

### Source requirement

Issue #17 requires payment dates to be recorded and displayed, along with invoice amount due, due date, and days overdue.

Issue #18 requires shipment status information to remain available for at least 30 days after the later of full delivery and payment.

Sources: [Issue #17](https://github.com/aacayanan/cookies-n-cream/issues/17); [Issue #18](https://github.com/aacayanan/cookies-n-cream/issues/18).

The current shipment implementation uses the later of `delivered_at` and `payment_received_at`, plus 30 days, as an interim interpretation. The decision log states that invoice due dates, payment allocations, and partial-payment balances remain open under DEC-009.

Sources: [`meeting-notes/DECISIONS.md`, DEC-021](../../meeting-notes/DECISIONS.md); [`backend/db/init/README.md`, Shipment retention](../../backend/db/init/README.md).

### Options and consequences

| Option | Consequences |
|---|---|
| Use the date the order is fully paid | Aligns retention with completion of the payment obligation, but requires tracking partial payments and determining when the balance reaches zero. |
| Use the date of the most recent payment transaction | Preserves payment activity timing, but may extend retention whenever another payment is recorded and does not by itself establish that the invoice is fully paid. |
| Use the invoice due date | Supports overdue reporting, but does not prove that payment occurred and could allow retention to expire while an invoice remains unpaid. |
| Use the date payment is first received | Simple to record, but may not reflect the completion of a partially paid invoice. |

The requirement establishes “payment” as a retention milestone but does not define whether that means first payment, full payment, latest payment, or invoice due date.

### Current interim behavior

C4 currently treats `payment_received_at` as the payment milestone and retains the shipment until 30 days after the later of delivery and that payment date. This is an implementation interpretation, not a final DEC-009 approval.

### Needed answer and blocked work

The project owner must identify the payment event and date that satisfy the retention requirement, especially for partial payments.

C3 payment recording, invoice balances, due-date reporting, and population of the shipment payment field depend on this answer. Shipment tracking, status history, shipping options, loss/damage records, and reports can proceed without changing the retention rule. The retention implementation can remain provisional but must be revisited after DEC-009 is confirmed.