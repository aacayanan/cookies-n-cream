# ICE TRACK — database schema overview

**Ticket #30 · Read-only schema snapshot · December 2, 2026**

This document describes the SQL in the uploaded repository, not a live database inspection. The checked-out `Nico` branch is at `6d79fad` (12 tables). The archive also contains `origin/main` at `081649b`, where [issue #15](https://github.com/aacayanan/cookies-n-cream/issues/15) has already merged via [PR #31](https://github.com/aacayanan/cookies-n-cream/pull/31). The primary diagram and dictionary below describe that latest merged schema (17 tables). The pre-expansion snapshot is included at the end so the current checkout remains reviewable.

**Sources:** [Local baseline](../../backend/db/init/01_schema.sql) · [Pinned baseline](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql) · [Merged expansion SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql) · [Historical Supabase migration](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql) · [Migration README](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/README.md)

A newly initialized database on the merged revision runs `01_schema.sql` followed by `02_20261202_c1_schema_expansion.sql`. Docker only runs init scripts on an empty data directory; an existing volume may still be on the baseline. Update this snapshot after later schema changes merge. No schema changes or deployment are part of this ticket.

**Update 12/02/26 (C3 — order entry):** `backend/db/init/04_20261202_c3_orders.sql` adds the order dates, shipping type, server-computed totals and payment milestone to `orders`, plus the `inventory_reservations` and `order_payments` tables and the `reservation_status` enum. Those are documented in the sections below. The C4 shipment-catalogue tables (`regions`, `shipping_methods`, `shipping_vendors`, `shipping_rates`, `shipment_boxes`, `shipment_box_items`, `shipment_loss_damage`) live in `03_20261202_c4_shipments.sql` and the project notebook.

## 1. Current ER diagram (after #15)

Each line is an actual foreign key, labeled with the child column. `||` means exactly one; `|o` means zero or one; `o{` means zero or many. Solid lines indicate identifying relationships (the shared user/profile primary key); dashed lines are non-identifying. `PK`, `FK`, and `UK` mark primary, foreign, and single-column unique keys. Composite uniqueness and exact numeric precision are listed in the dictionary.

```mermaid
erDiagram
    users {
        uuid id PK
        text email UK
        text password_hash
        timestamptz created_at
    }
    sessions {
        text token PK
        uuid user_id FK
        timestamptz created_at
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz last_seen_at
    }
    organizations {
        uuid id PK
        text name UK
        timestamptz created_at
        timestamptz updated_at
    }
    profiles {
        uuid id PK, FK
        uuid org_id FK
        text full_name
        user_role role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    invitations {
        uuid id PK
        uuid org_id FK
        text email
        user_role role
        text token_hash UK
        timestamptz expires_at
        timestamptz accepted_at
        uuid invited_by FK
        timestamptz created_at
    }
    customers {
        uuid id PK
        uuid org_id FK
        text name
        text email
        text phone
        text notes
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
        customer_status status
    }
    customer_addresses {
        uuid id PK
        uuid customer_id FK
        customer_address_kind kind
        text address_line_1
        text address_line_2
        text city
        text state
        text postal_code
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    product_flavors {
        uuid id PK
        text name UK
        text description
        text image_key
        integer sort_order
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    container_sizes {
        uuid id PK
        text name UK
        text description
        integer sort_order
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    inventory_items {
        uuid id PK
        text sku UK
        text name
        text description
        text category
        integer quantity_on_hand
        integer reorder_level
        numeric unit_price
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
        uuid flavor_id FK
        uuid container_size_id FK
        integer quantity_committed
        integer quantity_available
        timestamptz deactivated_at
        uuid deactivated_by FK
    }
    orders {
        uuid id PK
        uuid org_id FK
        bigint order_number UK
        uuid customer_id FK
        order_status status
        text notes
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    order_items {
        uuid id PK
        uuid order_id FK
        uuid inventory_item_id FK
        integer quantity
        numeric unit_price
        numeric line_total
        timestamptz created_at
        timestamptz updated_at
    }
    shipments {
        uuid id PK
        uuid org_id FK
        uuid order_id FK
        text carrier
        text tracking_number UK
        shipment_status status
        timestamptz shipped_at
        date estimated_delivery_date
        timestamptz delivered_at
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipment_events {
        uuid id PK
        uuid shipment_id FK
        shipment_status status
        text location
        text notes
        timestamptz occurred_at
        uuid created_by FK
        timestamptz created_at
    }
    trouble_tickets {
        uuid id PK
        uuid org_id FK
        bigint ticket_number UK
        uuid order_id FK
        uuid shipment_id FK
        text title
        text description
        ticket_priority priority
        ticket_status status
        uuid created_by FK
        uuid assigned_to FK
        timestamptz resolved_at
        timestamptz created_at
        timestamptz updated_at
    }
    planned_receipts {
        uuid id PK
        uuid inventory_item_id FK
        date expected_date
        integer expected_quantity
        integer received_quantity
        planned_receipt_status status
        timestamptz received_at
        text notes
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    inventory_movements {
        uuid id PK
        uuid inventory_item_id FK
        inventory_movement_type movement_type
        integer quantity_delta
        inventory_disposition disposition
        uuid order_id FK
        uuid planned_receipt_id FK
        text notes
        timestamptz occurred_at
        uuid created_by FK
        timestamptz created_at
    }
    users ||..o{ sessions : user_id
    users ||--o| profiles : id
    organizations ||..o{ profiles : org_id
    organizations ||..o{ invitations : org_id
    profiles |o..o{ invitations : invited_by
    organizations ||..o{ customers : org_id
    profiles |o..o{ customers : created_by
    customers ||..o{ customer_addresses : customer_id
    profiles |o..o{ customer_addresses : created_by
    profiles |o..o{ product_flavors : created_by
    profiles |o..o{ container_sizes : created_by
    profiles |o..o{ inventory_items : created_by
    product_flavors ||..o{ inventory_items : flavor_id
    container_sizes ||..o{ inventory_items : container_size_id
    profiles |o..o{ inventory_items : deactivated_by
    organizations ||..o{ orders : org_id
    customers ||..o{ orders : customer_id
    profiles |o..o{ orders : created_by
    orders ||..o{ order_items : order_id
    inventory_items ||..o{ order_items : inventory_item_id
    organizations ||..o{ shipments : org_id
    orders ||..o{ shipments : order_id
    profiles |o..o{ shipments : created_by
    shipments ||..o{ shipment_events : shipment_id
    profiles |o..o{ shipment_events : created_by
    organizations ||..o{ trouble_tickets : org_id
    orders |o..o{ trouble_tickets : order_id
    shipments |o..o{ trouble_tickets : shipment_id
    profiles |o..o{ trouble_tickets : created_by
    profiles |o..o{ trouble_tickets : assigned_to
    inventory_items ||..o{ planned_receipts : inventory_item_id
    profiles |o..o{ planned_receipts : created_by
    inventory_items ||..o{ inventory_movements : inventory_item_id
    orders |o..o{ inventory_movements : order_id
    planned_receipts |o..o{ inventory_movements : planned_receipt_id
    profiles |o..o{ inventory_movements : created_by
```

## 2. Current data dictionary

All tables and enums are in `public`. **Required** means non-null (including primary keys and identity columns); generated columns without explicit `NOT NULL` are labeled separately. `CASCADE` deletes dependent rows; `RESTRICT` prevents deletion while referenced; `SET NULL` preserves the dependent row and clears its reference. `btrim(x) <> ''` rejects blank/space-only strings.

Each table links directly to the SQL defining its columns. Generated UUIDs use `gen_random_uuid()`; `now()` is the transaction timestamp. All `updated_at` columns have a `BEFORE UPDATE` trigger invoking `set_updated_at()` (see [baseline triggers](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L206-L248) and [address](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L67-L86), [catalogue](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L125-L153), [receipt](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L296-L298) triggers).

### `users`

Stores locally managed login accounts. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L50-L55)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `email` | `text` | Yes | Unique; Check `btrim(email) <> ''` |
| `password_hash` | `text` | Yes | — |
| `created_at` | `timestamptz` | Yes | Default `now()` |

### `sessions`

Tracks backend-issued login sessions. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L58-L65)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `token` | `text` | Yes | PK |
| `user_id` | `uuid` | Yes | FK → `users.id`; `CASCADE` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `expires_at` | `timestamptz` | Yes | — |
| `revoked_at` | `timestamptz` | No | — |
| `last_seen_at` | `timestamptz` | No | — |

### `organizations`

Groups accounts and business records by customer organization. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L69-L74)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `name` | `text` | Yes | Unique; Check `btrim(name) <> ''` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `profiles`

Stores a user’s name, role, organization and active status. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L76-L84)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; FK → `users.id`; `CASCADE` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `RESTRICT` |
| `full_name` | `text` | Yes | — |
| `role` | `user_role` | Yes | Default `'member'` |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `invitations`

Tracks single-use invitations to an organization. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L88-L98)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `CASCADE` |
| `email` | `text` | Yes | Check `btrim(email) <> ''` |
| `role` | `user_role` | Yes | Default `'member'` |
| `token_hash` | `text` | Yes | Unique |
| `expires_at` | `timestamptz` | Yes | — |
| `accepted_at` | `timestamptz` | No | — |
| `invited_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |

### `customers`

Stores customer contact details and customer status. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L100-L115) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L64-L65) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L111-L116)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `RESTRICT` |
| `name` | `text` | Yes | Check `btrim(name) <> ''` |
| `email` | `text` | No | — |
| `phone` | `text` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |
| `status` | `customer_status` | Yes | Default `'ok'` |

### `customer_addresses`

Stores separate shipping and billing addresses for customers. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L71-L84)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `customer_id` | `uuid` | Yes | FK → `customers.id`; `CASCADE` |
| `kind` | `customer_address_kind` | Yes | — |
| `address_line_1` | `text` | Yes | Check `btrim(address_line_1) <> ''` |
| `address_line_2` | `text` | No | — |
| `city` | `text` | No | — |
| `state` | `text` | No | — |
| `postal_code` | `text` | No | — |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

**Table constraints:**
- `unique (customer_id, kind)`

### `product_flavors`

Stores the global list of product flavors. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L132-L141)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `name` | `text` | Yes | Unique; Check `btrim(name) <> ''` |
| `description` | `text` | No | — |
| `image_key` | `text` | No | Check `image_key is null or btrim(image_key) <> ''`; filename under `frontend/src/assets/inventory-pictures/` |
| `sort_order` | `integer` | Yes | Default `0` |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `container_sizes`

Stores the global list of container sizes. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L143-L152)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `name` | `text` | Yes | Unique; Check `btrim(name) <> ''` |
| `description` | `text` | No | — |
| `sort_order` | `integer` | Yes | Default `0` |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `inventory_items`

Stores products, prices and stock counts in the shared supplier inventory. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L117-L130) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L173-L175) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L206-L208) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L230-L232) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L237-L239) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L243-L245) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L260-L262) · [Alter table](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L269-L271)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `sku` | `text` | Yes | Unique; Check `btrim(sku) <> ''` |
| `name` | `text` | Yes | Check `btrim(name) <> ''` |
| `description` | `text` | No | — |
| `category` | `text` | No | — |
| `quantity_on_hand` | `integer` | Yes | Default `0`; Check `quantity_on_hand >= 0` |
| `reorder_level` | `integer` | Yes | Default `0`; Check `reorder_level >= 0` |
| `unit_price` | `numeric(12,2)` | Yes | Default `0`; Check `unit_price >= 0` |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |
| `flavor_id` | `uuid` | Yes | FK → `product_flavors.id`; `RESTRICT` |
| `container_size_id` | `uuid` | Yes | FK → `container_sizes.id`; `RESTRICT` |
| `quantity_committed` | `integer` | Yes | Default `0`; Check `quantity_committed >= 0` |
| `quantity_available` | `integer` | Generated | Stored generated: `quantity_on_hand - quantity_committed` |
| `deactivated_at` | `timestamptz` | No | — |
| `deactivated_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |

**Table constraints:**
- `constraint inventory_items_committed_lte_on_hand_check check (quantity_committed <= quantity_on_hand)`
- `constraint inventory_items_deactivated_implies_inactive_check check (deactivated_at is null or not is_active)`

### `orders`

Stores customer orders and their workflow status. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L132-L142)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `RESTRICT` |
| `order_number` | `bigint` | Yes | Unique; Generated identity |
| `customer_id` | `uuid` | Yes | FK → `customers.id`; `RESTRICT` |
| `status` | `order_status` | Yes | Default `'pending'` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |
| `requested_shipping_type` | `text` | No | Requested shipping type (C3, ORD-005) |
| `requested_receipt_date` | `date` | No | Desired receipt date (C3, ORD-005) |
| `expected_ship_date` | `date` | No | Expected ship date (C3, ORD-005) |
| `subtotal_amount` | `numeric(12,2)` | Yes | Default `0`; check `>= 0`; server sum of line totals (ORD-006) |
| `shipping_cost` | `numeric(12,2)` | Yes | Default `0`; check `>= 0`; incurred shipping, sum of the shipments (ORD-006) |
| `billed_shipping_amount` | `numeric(12,2)` | Yes | Default `0`; check `>= 0`; shipping already billed (ORD-014) |
| `shipping_adjustment_amount` | `numeric(12,2)` | Yes | Default `0`; incurred minus billed (positive = charge due, negative = refund) |
| `total_amount` | `numeric(12,2)` | Yes | Default `0`; check `>= 0`; subtotal plus shipping (ORD-006) |
| `payment_received_at` | `timestamptz` | No | Latest payment date, mirrored to the order's shipments (ORD-015) |

### `order_items`

Stores the inventory items, quantities and prices on each order. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L144-L155)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `order_id` | `uuid` | Yes | FK → `orders.id`; `CASCADE` |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id`; `RESTRICT` |
| `quantity` | `integer` | Yes | Check `quantity > 0` |
| `unit_price` | `numeric(12,2)` | Yes | Check `unit_price >= 0` |
| `line_total` | `numeric(12,2)` | Generated | Stored generated: `quantity * unit_price` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

**Table constraints:**
- `unique (order_id, inventory_item_id)`

### `inventory_reservations`

The auditable per-line stock claim an order holds (C3, ORD-010). The atomic counter remains `inventory_items.quantity_committed`; this table records how much each order line reserved and how much a shipment has consumed.

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `order_id` | `uuid` | Yes | FK → `orders.id`; `CASCADE` |
| `order_item_id` | `uuid` | Yes | FK → `order_items.id`; `CASCADE`; Unique (one reservation per line) |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id`; `RESTRICT` |
| `quantity` | `integer` | Yes | Check `quantity > 0` |
| `consumed_quantity` | `integer` | Yes | Default `0`; check `0 <= consumed_quantity <= quantity` |
| `status` | `reservation_status` | Yes | Default `'active'` |
| `released_at` | `timestamptz` | No | Set when the reservation is released |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `order_payments`

One row per recorded payment (C3, ORD-015). DEC-009's accounting detail remains open, so the table records the date and amount without allocating them.

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `order_id` | `uuid` | Yes | FK → `orders.id`; `CASCADE` |
| `amount` | `numeric(12,2)` | Yes | Check `amount >= 0` |
| `received_on` | `date` | Yes | — |
| `notes` | `text` | No | — |
| `recorded_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |

### `shipments`

Tracks shipments belonging to orders. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L157-L175)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `RESTRICT` |
| `order_id` | `uuid` | Yes | FK → `orders.id`; `CASCADE` |
| `carrier` | `text` | No | — |
| `tracking_number` | `text` | No | Unique |
| `status` | `shipment_status` | Yes | Default `'pending'` |
| `shipped_at` | `timestamptz` | No | — |
| `estimated_delivery_date` | `date` | No | — |
| `delivered_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

**Table constraints:**
- `check ( delivered_at is null or shipped_at is null or delivered_at >= shipped_at )`

### `shipment_events`

Records shipment progress and status history. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L178-L187)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `shipment_id` | `uuid` | Yes | FK → `shipments.id`; `CASCADE` |
| `status` | `shipment_status` | Yes | — |
| `location` | `text` | No | — |
| `notes` | `text` | No | — |
| `occurred_at` | `timestamptz` | Yes | Default `now()` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |

### `trouble_tickets`

Tracks reported problems, assignments and resolution status. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L189-L204)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `org_id` | `uuid` | Yes | FK → `organizations.id`; `RESTRICT` |
| `ticket_number` | `bigint` | Yes | Unique; Generated identity |
| `order_id` | `uuid` | No | FK → `orders.id`; `SET NULL` |
| `shipment_id` | `uuid` | No | FK → `shipments.id`; `SET NULL` |
| `title` | `text` | Yes | Check `btrim(title) <> ''` |
| `description` | `text` | Yes | Check `btrim(description) <> ''` |
| `priority` | `ticket_priority` | Yes | Default `'medium'` |
| `status` | `ticket_status` | Yes | Default `'open'` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `assigned_to` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `resolved_at` | `timestamptz` | No | — |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

### `planned_receipts`

Schedules expected stock arrivals and records actual receipt. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L277-L294)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id`; `RESTRICT` |
| `expected_date` | `date` | Yes | — |
| `expected_quantity` | `integer` | Yes | Check `expected_quantity > 0` |
| `received_quantity` | `integer` | No | — |
| `status` | `planned_receipt_status` | Yes | Default `'planned'` |
| `received_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |
| `updated_at` | `timestamptz` | Yes | Default `now()` |

**Table constraints:**
- `check ( (status = 'planned' and received_at is null and received_quantity is null) or (status = 'received' and received_at is not null and received_quantity > 0) or (status = 'cancelled' and received_at is null and received_quantity is null) )`

### `inventory_movements`

Records stock increases, shipments and adjustments for audit history. [Table definition](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L323-L353)

| Column | Type | Required | Keys, defaults and constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | PK; Default `gen_random_uuid()` |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id`; `RESTRICT` |
| `movement_type` | `inventory_movement_type` | Yes | — |
| `quantity_delta` | `integer` | Yes | Check `quantity_delta <> 0` |
| `disposition` | `inventory_disposition` | No | — |
| `order_id` | `uuid` | No | FK → `orders.id`; `RESTRICT` |
| `planned_receipt_id` | `uuid` | No | FK → `planned_receipts.id`; `SET NULL` |
| `notes` | `text` | No | — |
| `occurred_at` | `timestamptz` | Yes | Default `now()` |
| `created_by` | `uuid` | No | FK → `profiles.id`; `SET NULL` |
| `created_at` | `timestamptz` | Yes | Default `now()` |

**Table constraints:**
- `check ( ( movement_type = 'receipt' and quantity_delta > 0 and disposition is null ) or ( movement_type = 'shipment' and quantity_delta < 0 and disposition = 'shipped' and order_id is not null ) or ( movement_type = 'adjustment' and quantity_delta <> 0 and (disposition is null or disposition in ('defective', 'spoilage')) ) )`

### Important behavior and limits

- **Organization scope:** `profiles`, `invitations`, `customers`, `orders`, `shipments` and `trouble_tickets` have direct `org_id` references. `customer_addresses`, `order_items` and `shipment_events` scope through their parents. Inventory, product references, planned receipts and movements are global supplier data. Separate single-column FKs do not enforce organization equality between related records. See [scope rules](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/README.md#L120-L135) and [baseline tables](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L49-L204).
- **Stock:** `quantity_available` is calculated as on-hand minus committed; committed cannot exceed on-hand. The `apply_inventory_movement()` function locks the stock row, changes stock and inserts a ledger entry in one transaction. The `receive_planned_receipt()` function locks the receipt, accepts only a positive quantity on a planned receipt, records a stock movement and marks the receipt received. See [stock constraints](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L220-L239), [movement function](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L381-L477) and [receipt function](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L479-L535).
- **SQL versus intended rules:** a PostgreSQL `CHECK` accepts an unknown (NULL) result. A received receipt with `received_at` but NULL `received_quantity`, or a shipment movement with a negative delta, an order and NULL `disposition`, can pass the corresponding table check. The functions reject those inputs. Receipt/adjustment movements are not prohibited by the table check from referencing an order. The ledger is intended to be append-only; no trigger in this migration enforces exclusive use of the write functions. See [receipt check](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L277-L294) and [movement check](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L323-L353).

## 3. Enums

| Enum | Allowed values (declaration order) | Source |
| --- | --- | --- |
| `user_role` | `admin`, `member` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L14-L14) |
| `order_status` | `pending`, `processing`, `ready_to_ship`, `shipped`, `delivered`, `cancelled` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L16-L23) |
| `shipment_status` | `pending`, `packed`, `shipped`, `in_transit`, `delivered`, `delayed`, `cancelled` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L25-L33) |
| `ticket_priority` | `low`, `medium`, `high`, `urgent` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L35-L40) |
| `ticket_status` | `open`, `in_progress`, `resolved`, `closed` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L42-L47) |
| `customer_status` | `preferred`, `ok`, `shaky` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L29-L29) |
| `customer_address_kind` | `shipping`, `billing` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L32-L32) |
| `inventory_movement_type` | `receipt`, `shipment`, `adjustment` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L35-L39) |
| `inventory_disposition` | `shipped`, `defective`, `spoilage` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L43-L47) |
| `planned_receipt_status` | `planned`, `received`, `cancelled` | [SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql#L50-L54) |
| `reservation_status` | `active`, `released`, `consumed` | [SQL](../../backend/db/init/04_20261202_c3_orders.sql) |

## 4. Local PostgreSQL vs. historical Supabase

The project moved off Supabase under [DEC-005](https://github.com/aacayanan/cookies-n-cream/blob/081649b/meeting-notes/DECISIONS.md#L155-L173). The historical migration was removed from the working tree; its contents were recovered from the Git history included in the upload. This comparison distinguishes the baseline port from the later #15 changes.

| Area | Historical Supabase | Local PostgreSQL | SQL references |
| --- | --- | --- | --- |
| Authentication | Managed `auth.users`; `profiles.id` references it with `CASCADE`. | Self-managed `public.users` with password hashes; `profiles.id` references it with `CASCADE`. New `sessions` table with a cascading user FK. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L39-L47); [local](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L49-L84) |
| Profile creation | Trigger on `auth.users` creates a profile; migration backfills existing accounts. | The Auth trigger/backfill is removed; local account creation and development seeding insert profiles in the same transaction as users, per schema comments. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L191-L228); [local](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L1-L10) |
| Organizations and invitations | Neither table exists; no `org_id` on shared tables. | Adds `organizations`, `invitations`, and required `org_id` on profiles, customers, orders, shipments and tickets. Organization deletion is restricted for those tables and cascades to invitations. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L39-L149); [local](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L67-L204) |
| Row-level security | RLS enabled on all eight public tables; no policies are defined in this migration. | RLS omitted; backend API handles access control, per schema comments. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L276-L285); [local](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L1-L10) |
| Triggers and indexes | Seven timestamp triggers and the shared lookup indexes. | Preserves these, adds an organization timestamp trigger plus indexes on `sessions.user_id` and six organization FKs. | [Supabase triggers](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L151-L189); [Supabase indexes](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L230-L274); [local triggers](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L206-L248); [local indexes](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L296-L315) |
| #15 expansion | Not present in this historical migration. | Adds five tables, five enums, customer status and addresses, product references, stock counters, retirement fields, receipt and movement functions. | [Expansion SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql) |

The baseline keeps the five historical enum definitions and the shared column constraints, defaults, generated values and FK delete behavior, except for the authentication target and additional tenancy columns described above.

## 5. Pre-#15 baseline (checked-out branch)

This is the schema actually present in the uploaded `Nico` working tree, defined by [01_schema.sql](../../backend/db/init/01_schema.sql). It contains 12 tables, 23 foreign keys and 5 enums. The following diagram shows every baseline relationship.

```mermaid
erDiagram
    users ||..o{ sessions : user_id
    users ||--o| profiles : id
    organizations ||..o{ profiles : org_id
    organizations ||..o{ invitations : org_id
    profiles |o..o{ invitations : invited_by
    organizations ||..o{ customers : org_id
    profiles |o..o{ customers : created_by
    profiles |o..o{ inventory_items : created_by
    organizations ||..o{ orders : org_id
    customers ||..o{ orders : customer_id
    profiles |o..o{ orders : created_by
    orders ||..o{ order_items : order_id
    inventory_items ||..o{ order_items : inventory_item_id
    organizations ||..o{ shipments : org_id
    orders ||..o{ shipments : order_id
    profiles |o..o{ shipments : created_by
    shipments ||..o{ shipment_events : shipment_id
    profiles |o..o{ shipment_events : created_by
    organizations ||..o{ trouble_tickets : org_id
    orders |o..o{ trouble_tickets : order_id
    shipments |o..o{ trouble_tickets : shipment_id
    profiles |o..o{ trouble_tickets : created_by
    profiles |o..o{ trouble_tickets : assigned_to
```

To reconstruct the baseline dictionary from section 2, omit the five new tables below and reverse only the listed column changes. All remaining table definitions, keys and FK delete actions are unchanged.

| Table | Difference before #15 |
| --- | --- |
| `customer_addresses` | Table does not exist. |
| `product_flavors`.   | Table does not exist. |
| `container_sizes`    | Table does not exist. |
| `planned_receipts`.  | Table does not exist. |
| `inventory_movements`| Table does not exist. |
| `customers`          | No `status` column. Instead contains nullable `text` columns `address_line_1`, `address_line_2`, `city`, `state`, `postal_code`.|
| `inventory_items`    | No `flavor_id`, `container_size_id`, `quantity_committed`, `quantity_available`, `deactivated_at`, or `deactivated_by`; no associated expansion constraints or FKs. |

Only the first five enums in section 3 exist in the baseline. The two inventory write functions and new table triggers are absent. See [baseline customer and inventory definitions](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/01_schema.sql#L100-L130) and [expansion SQL](https://github.com/aacayanan/cookies-n-cream/blob/081649b/backend/db/init/02_20261202_c1_schema_expansion.sql).

## 6. C5 trouble ticket migration

[Migration 05](../../backend/db/init/05_20261202_c5_trouble_tickets.sql) extends
the baseline ticket lifecycle and adds the following relationships. It retains
the existing `ticket_status` enum. The API uses `open`, `in_progress`, and
`closed`, treating legacy `resolved` as Closed on reads and queries.

```mermaid
erDiagram
    organizations ||..o{ ticket_typical_problems : org_id
    ticket_typical_problems ||..o{ ticket_recommended_actions : problem_id
    ticket_typical_problems |o..o{ trouble_tickets : typical_problem_id
    customers |o..o{ trouble_tickets : customer_id
    inventory_movements |o..o| trouble_tickets : inventory_movement_id
```

| Table | Added columns and constraints |
| --- | --- |
| `trouble_tickets` | `reporter_kind` is required text (`internal` by default or `customer`). `reporter_name` is nullable nonblank text and is required for customer reports. `problem_type` is required nonblank text, default `General`. `reported_on` is a required date, default current UTC date. `detected_on` (date), `resolution` (text), and `shortage_lines` (JSONB) are nullable. `source_module` is required text (`manual` by default, `order_entry`, `inventory`, or `shipment_tracking`). The nullable UUID FKs `customer_id`, `typical_problem_id`, and `inventory_movement_id` all use `ON DELETE SET NULL`. `inventory_movement_id` is unique. |
| `ticket_typical_problems` | Generated UUID PK `id`. Required UUID `org_id` references `organizations.id` with `ON DELETE CASCADE`. Required nonblank text `name` is unique per organization. |
| `ticket_recommended_actions` | Generated UUID PK `id`. Required UUID `problem_id` references `ticket_typical_problems.id` with `ON DELETE CASCADE`. Required nonblank text `action` is unique per problem. |

`inventory_removal_opens_ticket` inserts a ticket after a negative inventory
adjustment with a `defective` or `spoilage` disposition. It uses the actor's
organization because the inventory ledger is global. The insert shares the
inventory transaction. [Trigger and function](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L53-L100)
