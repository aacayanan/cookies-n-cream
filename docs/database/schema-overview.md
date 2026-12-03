# ICE TRACK — database schema overview

**Ticket #30 · Read-only schema snapshot · December 3, 2026**

This snapshot describes the checked-in PostgreSQL SQL, not the contents of a running database. [Issue #15](https://github.com/aacayanan/cookies-n-cream/issues/15) has already merged. The current schema includes all ten initialization files, through the inventory flavor image migration: **32 tables, 81 foreign keys, 13 enums**. The original pre-#15 diagram is retained for history only.

A fresh Docker database runs these scripts in filename order. Existing volumes do not automatically run newly added scripts. See the [migration README](../../backend/db/init/README.md) for the existing-volume procedure. Update this snapshot after future migrations merge.

## 1. Migration inventory

| SQL source | Tables | FKs | Enums |
| --- | ---: | ---: | ---: |
| [`01_schema.sql`](../../backend/db/init/01_schema.sql) | 12 | 23 | 5 |
| [`02_20261202_c1_schema_expansion.sql`](../../backend/db/init/02_20261202_c1_schema_expansion.sql) | 17 | 36 | 10 |
| [`03_20261202_c4_shipments.sql`](../../backend/db/init/03_20261202_c4_shipments.sql) | 24 | 63 | 12 |
| [`04_20261202_c3_orders.sql`](../../backend/db/init/04_20261202_c3_orders.sql) | 26 | 68 | 13 |
| [`05_20261202_c5_trouble_tickets.sql`](../../backend/db/init/05_20261202_c5_trouble_tickets.sql) | 28 | 73 | 13 |
| [`06_20261202_c6_help_content.sql`](../../backend/db/init/06_20261202_c6_help_content.sql) | 29 | 75 | 13 |
| [`07_20261202_c6_value_lists.sql`](../../backend/db/init/07_20261202_c6_value_lists.sql) | 30 | 77 | 13 |
| [`08_20261202_c6_validation_settings.sql`](../../backend/db/init/08_20261202_c6_validation_settings.sql) | 31 | 79 | 13 |
| [`09_20261202_c6_ticket_status_history.sql`](../../backend/db/init/09_20261202_c6_ticket_status_history.sql) | 32 | 81 | 13 |
| [`10_20261203_inventory_flavor_images.sql`](../../backend/db/init/10_20261203_inventory_flavor_images.sql) | 32 | 81 | 13 |

Counts are cumulative, after the indicated migration.

## 2. Current ER diagram

[Full-size visual ER diagram](erDiagramCurrent.png) · [Original baseline diagram](erDiagramBaseline.png)

The complete Mermaid diagram below shows all columns and actual foreign keys. `||` = exactly one, `|o` = zero or one, `o{` = zero or many, `o|` = zero or one on the child side. Solid links identify foreign keys that are part of the child primary key; other links are dashed. `PK` marks each component of a primary key, `FK` a foreign key, and `UK` a single-column unique key. Composite unique constraints and numeric precision are in the dictionary. Nullable foreign keys have an optional parent.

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
        text requested_shipping_type
        date requested_receipt_date
        date expected_ship_date
        numeric subtotal_amount
        numeric shipping_cost
        numeric billed_shipping_amount
        numeric shipping_adjustment_amount
        numeric total_amount
        timestamptz payment_received_at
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
        text tracking_number
        shipment_status status
        timestamptz shipped_at
        date estimated_delivery_date
        timestamptz delivered_at
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
        uuid destination_address_id FK
        text destination_address_line_1
        text destination_address_line_2
        text destination_city
        text destination_state
        text destination_postal_code
        uuid destination_region_id FK
        numeric shipping_cost
        timestamptz payment_received_at
        uuid reshipment_of_shipment_id FK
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
        text reporter_kind
        text reporter_name
        uuid customer_id FK
        text problem_type
        uuid typical_problem_id FK
        date reported_on
        date detected_on
        text resolution
        text source_module
        uuid inventory_movement_id FK, UK
        jsonb shortage_lines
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
        uuid region_id FK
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
    regions {
        uuid id PK
        text name UK
        text description
        integer sort_order
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipping_methods {
        uuid id PK
        uuid org_id FK
        uuid region_id FK
        text name
        text shipping_type
        text description
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipping_vendors {
        uuid id PK
        uuid org_id FK
        uuid region_id FK
        text name
        text shipping_type
        vendor_rating rating
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipping_rates {
        uuid id PK
        uuid org_id FK
        uuid shipping_vendor_id FK
        uuid shipping_method_id FK
        uuid region_id FK
        numeric rate
        date effective_from
        boolean is_active
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipment_boxes {
        uuid id PK
        uuid shipment_id FK
        integer box_number
        uuid shipping_method_id FK
        uuid shipping_vendor_id FK
        numeric shipping_cost
        text notes
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    shipment_box_items {
        uuid id PK
        uuid shipment_box_id FK
        uuid order_item_id FK
        integer quantity
        timestamptz created_at
        timestamptz updated_at
    }
    shipment_loss_damage {
        uuid id PK
        uuid shipment_id FK
        uuid shipment_box_id FK
        shipment_loss_damage_type problem_type
        text description
        uuid shipping_vendor_id FK
        numeric cost
        uuid ticket_id FK
        uuid reported_by FK
        timestamptz reported_at
        timestamptz created_at
        timestamptz updated_at
    }
    inventory_reservations {
        uuid id PK
        uuid order_id FK
        uuid order_item_id FK, UK
        uuid inventory_item_id FK
        integer quantity
        integer consumed_quantity
        reservation_status status
        timestamptz released_at
        timestamptz created_at
        timestamptz updated_at
    }
    order_payments {
        uuid id PK
        uuid order_id FK
        numeric amount
        date received_on
        text notes
        uuid recorded_by FK
        timestamptz created_at
    }
    ticket_typical_problems {
        uuid id PK
        uuid org_id FK
        text name
    }
    ticket_recommended_actions {
        uuid id PK
        uuid problem_id FK
        text action
    }
    help_content {
        uuid org_id PK, FK
        text help_key PK
        text body
        uuid updated_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    value_list_items {
        uuid org_id PK, FK
        text list_key PK
        text value PK
        integer sort_order
        uuid updated_by FK
        timestamptz created_at
    }
    validation_settings {
        uuid org_id PK, FK
        text setting_key PK
        numeric value
        uuid updated_by FK
        timestamptz created_at
        timestamptz updated_at
    }
    ticket_status_history {
        bigint id PK
        uuid ticket_id FK
        uuid org_id FK
        ticket_status from_status
        ticket_status to_status
        timestamptz changed_at
    }
    users ||..o{ sessions : user_id
    users ||--o| profiles : id
    organizations ||..o{ profiles : org_id
    organizations ||..o{ invitations : org_id
    profiles |o..o{ invitations : invited_by
    organizations ||..o{ customers : org_id
    profiles |o..o{ customers : created_by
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
    customer_addresses |o..o{ shipments : destination_address_id
    regions |o..o{ shipments : destination_region_id
    shipments |o..o{ shipments : reshipment_of_shipment_id
    shipments ||..o{ shipment_events : shipment_id
    profiles |o..o{ shipment_events : created_by
    organizations ||..o{ trouble_tickets : org_id
    orders |o..o{ trouble_tickets : order_id
    shipments |o..o{ trouble_tickets : shipment_id
    profiles |o..o{ trouble_tickets : created_by
    profiles |o..o{ trouble_tickets : assigned_to
    customers |o..o{ trouble_tickets : customer_id
    ticket_typical_problems |o..o{ trouble_tickets : typical_problem_id
    inventory_movements |o..o| trouble_tickets : inventory_movement_id
    customers ||..o{ customer_addresses : customer_id
    profiles |o..o{ customer_addresses : created_by
    regions |o..o{ customer_addresses : region_id
    profiles |o..o{ product_flavors : created_by
    profiles |o..o{ container_sizes : created_by
    inventory_items ||..o{ planned_receipts : inventory_item_id
    profiles |o..o{ planned_receipts : created_by
    inventory_items ||..o{ inventory_movements : inventory_item_id
    orders |o..o{ inventory_movements : order_id
    planned_receipts |o..o{ inventory_movements : planned_receipt_id
    profiles |o..o{ inventory_movements : created_by
    profiles |o..o{ regions : created_by
    organizations ||..o{ shipping_methods : org_id
    regions ||..o{ shipping_methods : region_id
    profiles |o..o{ shipping_methods : created_by
    organizations ||..o{ shipping_vendors : org_id
    regions ||..o{ shipping_vendors : region_id
    profiles |o..o{ shipping_vendors : created_by
    organizations ||..o{ shipping_rates : org_id
    shipping_vendors ||..o{ shipping_rates : shipping_vendor_id
    shipping_methods ||..o{ shipping_rates : shipping_method_id
    regions ||..o{ shipping_rates : region_id
    profiles |o..o{ shipping_rates : created_by
    shipments ||..o{ shipment_boxes : shipment_id
    shipping_methods ||..o{ shipment_boxes : shipping_method_id
    shipping_vendors ||..o{ shipment_boxes : shipping_vendor_id
    profiles |o..o{ shipment_boxes : created_by
    shipment_boxes ||..o{ shipment_box_items : shipment_box_id
    order_items ||..o{ shipment_box_items : order_item_id
    shipments ||..o{ shipment_loss_damage : shipment_id
    shipment_boxes |o..o{ shipment_loss_damage : shipment_box_id
    shipping_vendors ||..o{ shipment_loss_damage : shipping_vendor_id
    trouble_tickets |o..o{ shipment_loss_damage : ticket_id
    profiles |o..o{ shipment_loss_damage : reported_by
    orders ||..o{ inventory_reservations : order_id
    order_items ||..o| inventory_reservations : order_item_id
    inventory_items ||..o{ inventory_reservations : inventory_item_id
    orders ||..o{ order_payments : order_id
    profiles |o..o{ order_payments : recorded_by
    organizations ||..o{ ticket_typical_problems : org_id
    ticket_typical_problems ||..o{ ticket_recommended_actions : problem_id
    organizations ||--o{ help_content : org_id
    profiles |o..o{ help_content : updated_by
    organizations ||--o{ value_list_items : org_id
    profiles |o..o{ value_list_items : updated_by
    organizations ||--o{ validation_settings : org_id
    profiles |o..o{ validation_settings : updated_by
    trouble_tickets ||..o{ ticket_status_history : ticket_id
    organizations ||..o{ ticket_status_history : org_id
```

## 3. Current data dictionary

Every column is listed. **Required** reflects SQL nullability (including primary keys and identity columns), not UI validation. Stored generated columns have no explicit `NOT NULL` declaration. Defaults and checks below are SQL clauses; `—` means none declared. `CASCADE` deletes referencing rows; `RESTRICT` blocks deletion; `SET NULL` retains the child and clears the reference. A PostgreSQL `CHECK` can pass when its result is unknown (NULL). Source links point to the definitions, including later alterations.

### Accounts and organizations

#### `users`

Locally managed login accounts. [01:L50–55](../../backend/db/init/01_schema.sql#L50-L55)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L51](../../backend/db/init/01_schema.sql#L51) |
| `email` | `text` | Yes | UK | `check (btrim(email) <> '')` | [01:L52](../../backend/db/init/01_schema.sql#L52) |
| `password_hash` | `text` | Yes | — | — | [01:L53](../../backend/db/init/01_schema.sql#L53) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L54](../../backend/db/init/01_schema.sql#L54) |

#### `sessions`

Backend-issued session tokens and expiration/revocation times. [01:L58–65](../../backend/db/init/01_schema.sql#L58-L65)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `token` | `text` | Yes | PK | — | [01:L59](../../backend/db/init/01_schema.sql#L59) |
| `user_id` | `uuid` | Yes | FK → `users.id` / CASCADE | — | [01:L60](../../backend/db/init/01_schema.sql#L60) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L61](../../backend/db/init/01_schema.sql#L61) |
| `expires_at` | `timestamptz` | Yes | — | — | [01:L62](../../backend/db/init/01_schema.sql#L62) |
| `revoked_at` | `timestamptz` | No | — | — | [01:L63](../../backend/db/init/01_schema.sql#L63) |
| `last_seen_at` | `timestamptz` | No | — | — | [01:L64](../../backend/db/init/01_schema.sql#L64) |

Explicit indexes (in addition to PK/unique indexes): `sessions_user_id_idx` `(user_id)` ([01:L296–297](../../backend/db/init/01_schema.sql#L296-L297)).

#### `organizations`

Tenant organizations. [01:L69–74](../../backend/db/init/01_schema.sql#L69-L74)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L70](../../backend/db/init/01_schema.sql#L70) |
| `name` | `text` | Yes | UK | `check (btrim(name) <> '')` | [01:L71](../../backend/db/init/01_schema.sql#L71) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L72](../../backend/db/init/01_schema.sql#L72) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L73](../../backend/db/init/01_schema.sql#L73) |

Triggers: `organizations_set_updated_at` ([01:L218–220](../../backend/db/init/01_schema.sql#L218-L220)).

#### `profiles`

User identity, role and organization membership. [01:L76–84](../../backend/db/init/01_schema.sql#L76-L84)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK; FK → `users.id` / CASCADE | — | [01:L77](../../backend/db/init/01_schema.sql#L77) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [01:L78](../../backend/db/init/01_schema.sql#L78) |
| `full_name` | `text` | Yes | — | — | [01:L79](../../backend/db/init/01_schema.sql#L79) |
| `role` | `user_role` | Yes | — | `default 'member'` | [01:L80](../../backend/db/init/01_schema.sql#L80) |
| `is_active` | `boolean` | Yes | — | `default true` | [01:L81](../../backend/db/init/01_schema.sql#L81) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L82](../../backend/db/init/01_schema.sql#L82) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L83](../../backend/db/init/01_schema.sql#L83) |

Explicit indexes (in addition to PK/unique indexes): `profiles_org_id_idx` `(org_id)` ([01:L299–300](../../backend/db/init/01_schema.sql#L299-L300)).

Triggers: `profiles_set_updated_at` ([01:L222–224](../../backend/db/init/01_schema.sql#L222-L224)).

#### `invitations`

Single-use organization invitation links. [01:L88–98](../../backend/db/init/01_schema.sql#L88-L98)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L89](../../backend/db/init/01_schema.sql#L89) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / CASCADE | — | [01:L90](../../backend/db/init/01_schema.sql#L90) |
| `email` | `text` | Yes | — | `check (btrim(email) <> '')` | [01:L91](../../backend/db/init/01_schema.sql#L91) |
| `role` | `user_role` | Yes | — | `default 'member'` | [01:L92](../../backend/db/init/01_schema.sql#L92) |
| `token_hash` | `text` | Yes | UK | — | [01:L93](../../backend/db/init/01_schema.sql#L93) |
| `expires_at` | `timestamptz` | Yes | — | — | [01:L94](../../backend/db/init/01_schema.sql#L94) |
| `accepted_at` | `timestamptz` | No | — | — | [01:L95](../../backend/db/init/01_schema.sql#L95) |
| `invited_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L96](../../backend/db/init/01_schema.sql#L96) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L97](../../backend/db/init/01_schema.sql#L97) |

Explicit indexes (in addition to PK/unique indexes): `invitations_org_id_idx` `(org_id)` ([01:L302–303](../../backend/db/init/01_schema.sql#L302-L303)).

### Customers and stock

#### `customers`

Customer master records and credit status. [01:L100–115](../../backend/db/init/01_schema.sql#L100-L115)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L101](../../backend/db/init/01_schema.sql#L101) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [01:L102](../../backend/db/init/01_schema.sql#L102) |
| `name` | `text` | Yes | — | `check (btrim(name) <> '')` | [01:L103](../../backend/db/init/01_schema.sql#L103) |
| `email` | `text` | No | — | — | [01:L104](../../backend/db/init/01_schema.sql#L104) |
| `phone` | `text` | No | — | — | [01:L105](../../backend/db/init/01_schema.sql#L105) |
| `notes` | `text` | No | — | — | [01:L111](../../backend/db/init/01_schema.sql#L111) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L112](../../backend/db/init/01_schema.sql#L112) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L113](../../backend/db/init/01_schema.sql#L113) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L114](../../backend/db/init/01_schema.sql#L114) |
| `status` | `customer_status` | Yes | — | `default 'ok'` | [02:L65](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L65) |

Explicit indexes (in addition to PK/unique indexes): `customers_created_by_idx` `(created_by)` ([01:L251–252](../../backend/db/init/01_schema.sql#L251-L252)); `customers_org_id_idx` `(org_id)` ([01:L305–306](../../backend/db/init/01_schema.sql#L305-L306)); `customers_status_idx` `(status)` ([02:L96–97](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L96-L97)).

Triggers: `customers_set_updated_at` ([01:L226–228](../../backend/db/init/01_schema.sql#L226-L228)).

#### `customer_addresses`

Shipping and billing addresses per customer. [02:L71–84](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L71-L84)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [02:L72](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L72) |
| `customer_id` | `uuid` | Yes | FK → `customers.id` / CASCADE | — | [02:L73](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L73) |
| `kind` | `customer_address_kind` | Yes | — | — | [02:L74](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L74) |
| `address_line_1` | `text` | Yes | — | `check (btrim(address_line_1) <> '')` | [02:L75](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L75) |
| `address_line_2` | `text` | No | — | — | [02:L76](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L76) |
| `city` | `text` | No | — | — | [02:L77](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L77) |
| `state` | `text` | No | — | — | [02:L78](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L78) |
| `postal_code` | `text` | No | — | — | [02:L79](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L79) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L80](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L80) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [02:L81](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L81) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [02:L82](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L82) |
| `region_id` | `uuid` | No | FK → `regions.id` / SET NULL | — | [03:L64](../../backend/db/init/03_20261202_c4_shipments.sql#L64) |

Table constraints:
- `unique (customer_id, kind)` — [02:L83](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L83)

Explicit indexes (in addition to PK/unique indexes): `customer_addresses_kind_idx` `(kind)` ([02:L90–91](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L90-L91)); `customer_addresses_created_by_idx` `(created_by)` ([02:L93–94](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L93-L94)); `customer_addresses_region_id_idx` `(region_id)` ([03:L66–67](../../backend/db/init/03_20261202_c4_shipments.sql#L66-L67)).

Triggers: `customer_addresses_set_updated_at` ([02:L86–88](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L86-L88)).

#### `product_flavors`

Global product flavor reference list. [02:L132–141](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L132-L141)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [02:L133](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L133) |
| `name` | `text` | Yes | UK | `check (btrim(name) <> '')` | [02:L134](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L134) |
| `description` | `text` | No | — | — | [02:L135](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L135) |
| `image_key` | `text` | No | — | `check (image_key is null or btrim(image_key) <> '')`; filename under `frontend/src/assets/inventory-pictures/` | [10:L14–19](../../backend/db/init/10_20261203_inventory_flavor_images.sql#L14-L19) |
| `sort_order` | `integer` | Yes | — | `default 0` | [02:L136](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L136) |
| `is_active` | `boolean` | Yes | — | `default true` | [02:L137](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L137) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L138](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L138) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [02:L139](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L139) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [02:L140](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L140) |

Explicit indexes (in addition to PK/unique indexes): `product_flavors_created_by_idx` `(created_by)` ([02:L162–163](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L162-L163)).

Triggers: `product_flavors_set_updated_at` ([02:L154–156](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L154-L156)).

#### `container_sizes`

Global package-size reference list. [02:L143–152](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L143-L152)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [02:L144](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L144) |
| `name` | `text` | Yes | UK | `check (btrim(name) <> '')` | [02:L145](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L145) |
| `description` | `text` | No | — | — | [02:L146](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L146) |
| `sort_order` | `integer` | Yes | — | `default 0` | [02:L147](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L147) |
| `is_active` | `boolean` | Yes | — | `default true` | [02:L148](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L148) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L149](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L149) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [02:L150](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L150) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [02:L151](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L151) |

Explicit indexes (in addition to PK/unique indexes): `container_sizes_created_by_idx` `(created_by)` ([02:L165–166](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L165-L166)).

Triggers: `container_sizes_set_updated_at` ([02:L158–160](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L158-L160)).

#### `inventory_items`

Global stock catalogue and inventory balances. [01:L117–130](../../backend/db/init/01_schema.sql#L117-L130)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L118](../../backend/db/init/01_schema.sql#L118) |
| `sku` | `text` | Yes | UK | `check (btrim(sku) <> '')` | [01:L119](../../backend/db/init/01_schema.sql#L119) |
| `name` | `text` | Yes | — | `check (btrim(name) <> '')` | [01:L120](../../backend/db/init/01_schema.sql#L120) |
| `description` | `text` | No | — | — | [01:L121](../../backend/db/init/01_schema.sql#L121) |
| `category` | `text` | No | — | — | [01:L122](../../backend/db/init/01_schema.sql#L122) |
| `quantity_on_hand` | `integer` | Yes | — | `default 0 check (quantity_on_hand >= 0)` | [01:L123](../../backend/db/init/01_schema.sql#L123) |
| `reorder_level` | `integer` | Yes | — | `default 0 check (reorder_level >= 0)` | [01:L124](../../backend/db/init/01_schema.sql#L124) |
| `unit_price` | `numeric(12, 2)` | Yes | — | `default 0 check (unit_price >= 0)` | [01:L125](../../backend/db/init/01_schema.sql#L125) |
| `is_active` | `boolean` | Yes | — | `default true` | [01:L126](../../backend/db/init/01_schema.sql#L126) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L127](../../backend/db/init/01_schema.sql#L127) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L128](../../backend/db/init/01_schema.sql#L128) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L129](../../backend/db/init/01_schema.sql#L129) |
| `flavor_id` | `uuid` | Yes | FK → `product_flavors.id` / RESTRICT | — | [02:L174](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L174); [02:L207](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L207) |
| `container_size_id` | `uuid` | Yes | FK → `container_sizes.id` / RESTRICT | — | [02:L175](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L175); [02:L208](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L208) |
| `quantity_committed` | `integer` | Yes | — | `default 0 check (quantity_committed >= 0)` | [02:L231–232](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L231-L232) |
| `quantity_available` | `integer` | No | — | `generated always as (quantity_on_hand - quantity_committed) stored` | [02:L244–245](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L244-L245) |
| `deactivated_at` | `timestamptz` | No | — | — | [02:L261](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L261) |
| `deactivated_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L262](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L262) |

Table constraints:
- `constraint inventory_items_committed_lte_on_hand_check check (quantity_committed <= quantity_on_hand)` — [02:L238–239](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L238-L239)
- `constraint inventory_items_deactivated_implies_inactive_check check (deactivated_at is null or not is_active)` — [02:L270–271](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L270-L271)

Explicit indexes (in addition to PK/unique indexes): `inventory_items_category_idx` `(category)` ([01:L254–255](../../backend/db/init/01_schema.sql#L254-L255)); `inventory_items_created_by_idx` `(created_by)` ([01:L257–258](../../backend/db/init/01_schema.sql#L257-L258)); `inventory_items_flavor_id_idx` `(flavor_id)` ([02:L210–211](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L210-L211)); `inventory_items_container_size_id_idx` `(container_size_id)` ([02:L213–214](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L213-L214)).

Triggers: `inventory_items_set_updated_at` ([01:L230–232](../../backend/db/init/01_schema.sql#L230-L232)).

#### `planned_receipts`

Expected inventory deliveries and their receipt state. [02:L277–294](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L277-L294)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [02:L278](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L278) |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id` / RESTRICT | — | [02:L279](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L279) |
| `expected_date` | `date` | Yes | — | — | [02:L280](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L280) |
| `expected_quantity` | `integer` | Yes | — | `check (expected_quantity > 0)` | [02:L281](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L281) |
| `received_quantity` | `integer` | No | — | — | [02:L282](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L282) |
| `status` | `planned_receipt_status` | Yes | — | `default 'planned'` | [02:L283](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L283) |
| `received_at` | `timestamptz` | No | — | — | [02:L284](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L284) |
| `notes` | `text` | No | — | — | [02:L285](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L285) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L286](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L286) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [02:L287](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L287) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [02:L288](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L288) |

Table constraints:
- `check ( (status = 'planned' and received_at is null and received_quantity is null) or (status = 'received' and received_at is not null and received_quantity > 0) or (status = 'cancelled' and received_at is null and received_quantity is null) )` — [02:L289–293](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L289-L293)

Explicit indexes (in addition to PK/unique indexes): `planned_receipts_inventory_item_id_idx` `(inventory_item_id)` ([02:L300–301](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L300-L301)); `planned_receipts_expected_date_idx` `(expected_date)` ([02:L303–304](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L303-L304)); `planned_receipts_status_idx` `(status)` ([02:L306–307](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L306-L307)); `planned_receipts_created_by_idx` `(created_by)` ([02:L309–310](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L309-L310)).

Triggers: `planned_receipts_set_updated_at` ([02:L296–298](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L296-L298)).

#### `inventory_movements`

Stock movement ledger and disposition. [02:L323–353](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L323-L353)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [02:L324](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L324) |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id` / RESTRICT | — | [02:L325](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L325) |
| `movement_type` | `inventory_movement_type` | Yes | — | — | [02:L326](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L326) |
| `quantity_delta` | `integer` | Yes | — | `check (quantity_delta <> 0)` | [02:L327](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L327) |
| `disposition` | `inventory_disposition` | No | — | — | [02:L328](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L328) |
| `order_id` | `uuid` | No | FK → `orders.id` / RESTRICT | — | [02:L329](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L329) |
| `planned_receipt_id` | `uuid` | No | FK → `planned_receipts.id` / SET NULL | — | [02:L330](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L330) |
| `notes` | `text` | No | — | — | [02:L331](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L331) |
| `occurred_at` | `timestamptz` | Yes | — | `default now()` | [02:L332](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L332) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [02:L333](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L333) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [02:L334](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L334) |

Table constraints:
- `check ( ( movement_type = 'receipt' and quantity_delta > 0 and disposition is null ) or ( movement_type = 'shipment' and quantity_delta < 0 and disposition = 'shipped' and order_id is not null ) or ( movement_type = 'adjustment' and quantity_delta <> 0 and (disposition is null or disposition in ('defective', 'spoilage')) ) )` — [02:L335–352](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L335-L352)

Explicit indexes (in addition to PK/unique indexes): `inventory_movements_item_time_idx` `(inventory_item_id, occurred_at desc)` ([02:L355–356](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L355-L356)); `inventory_movements_order_id_idx` `(order_id)` ([02:L358–359](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L358-L359)); `inventory_movements_type_time_idx` `(movement_type, occurred_at desc)` ([02:L361–362](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L361-L362)); `inventory_movements_planned_receipt_id_idx` `(planned_receipt_id)` ([02:L364–365](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L364-L365)); `inventory_movements_created_by_idx` `(created_by)` ([02:L367–368](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L367-L368)).

Triggers: `inventory_removal_opens_ticket` ([05:L98–102](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L98-L102)).

### Orders and payments

#### `orders`

Customer order headers, cost totals and payment milestone. [01:L132–142](../../backend/db/init/01_schema.sql#L132-L142)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L133](../../backend/db/init/01_schema.sql#L133) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [01:L134](../../backend/db/init/01_schema.sql#L134) |
| `order_number` | `bigint` | Yes | UK | `generated always as identity` | [01:L135](../../backend/db/init/01_schema.sql#L135) |
| `customer_id` | `uuid` | Yes | FK → `customers.id` / RESTRICT | — | [01:L136](../../backend/db/init/01_schema.sql#L136) |
| `status` | `order_status` | Yes | — | `default 'pending'` | [01:L137](../../backend/db/init/01_schema.sql#L137) |
| `notes` | `text` | No | — | — | [01:L138](../../backend/db/init/01_schema.sql#L138) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L139](../../backend/db/init/01_schema.sql#L139) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L140](../../backend/db/init/01_schema.sql#L140) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L141](../../backend/db/init/01_schema.sql#L141) |
| `requested_shipping_type` | `text` | No | — | — | [04:L42](../../backend/db/init/04_20261202_c3_orders.sql#L42) |
| `requested_receipt_date` | `date` | No | — | — | [04:L43](../../backend/db/init/04_20261202_c3_orders.sql#L43) |
| `expected_ship_date` | `date` | No | — | — | [04:L44](../../backend/db/init/04_20261202_c3_orders.sql#L44) |
| `subtotal_amount` | `numeric(12, 2)` | Yes | — | `default 0 check (subtotal_amount >= 0)` | [04:L45–46](../../backend/db/init/04_20261202_c3_orders.sql#L45-L46) |
| `shipping_cost` | `numeric(12, 2)` | Yes | — | `default 0 check (shipping_cost >= 0)` | [04:L47–48](../../backend/db/init/04_20261202_c3_orders.sql#L47-L48) |
| `billed_shipping_amount` | `numeric(12, 2)` | Yes | — | `default 0 check (billed_shipping_amount >= 0)` | [04:L49–50](../../backend/db/init/04_20261202_c3_orders.sql#L49-L50) |
| `shipping_adjustment_amount` | `numeric(12, 2)` | Yes | — | `default 0` | [04:L51](../../backend/db/init/04_20261202_c3_orders.sql#L51) |
| `total_amount` | `numeric(12, 2)` | Yes | — | `default 0 check (total_amount >= 0)` | [04:L52–53](../../backend/db/init/04_20261202_c3_orders.sql#L52-L53) |
| `payment_received_at` | `timestamptz` | No | — | — | [04:L54](../../backend/db/init/04_20261202_c3_orders.sql#L54) |

Explicit indexes (in addition to PK/unique indexes): `orders_customer_id_idx` `(customer_id)` ([01:L260–261](../../backend/db/init/01_schema.sql#L260-L261)); `orders_status_idx` `(status)` ([01:L263–264](../../backend/db/init/01_schema.sql#L263-L264)); `orders_created_by_idx` `(created_by)` ([01:L266–267](../../backend/db/init/01_schema.sql#L266-L267)); `orders_org_id_idx` `(org_id)` ([01:L308–309](../../backend/db/init/01_schema.sql#L308-L309)); `orders_payment_received_at_idx` `(payment_received_at)` ([04:L56–57](../../backend/db/init/04_20261202_c3_orders.sql#L56-L57)).

Triggers: `orders_set_updated_at` ([01:L234–236](../../backend/db/init/01_schema.sql#L234-L236)).

#### `order_items`

Products, quantities and prices on each order. [01:L144–155](../../backend/db/init/01_schema.sql#L144-L155)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L145](../../backend/db/init/01_schema.sql#L145) |
| `order_id` | `uuid` | Yes | FK → `orders.id` / CASCADE | — | [01:L146](../../backend/db/init/01_schema.sql#L146) |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id` / RESTRICT | — | [01:L147](../../backend/db/init/01_schema.sql#L147) |
| `quantity` | `integer` | Yes | — | `check (quantity > 0)` | [01:L148](../../backend/db/init/01_schema.sql#L148) |
| `unit_price` | `numeric(12, 2)` | Yes | — | `check (unit_price >= 0)` | [01:L149](../../backend/db/init/01_schema.sql#L149) |
| `line_total` | `numeric(12, 2)` | No | — | `generated always as (quantity * unit_price) stored` | [01:L150–151](../../backend/db/init/01_schema.sql#L150-L151) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L152](../../backend/db/init/01_schema.sql#L152) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L153](../../backend/db/init/01_schema.sql#L153) |

Table constraints:
- `unique (order_id, inventory_item_id)` — [01:L154](../../backend/db/init/01_schema.sql#L154)

Explicit indexes (in addition to PK/unique indexes): `order_items_order_id_idx` `(order_id)` ([01:L269–270](../../backend/db/init/01_schema.sql#L269-L270)); `order_items_inventory_item_id_idx` `(inventory_item_id)` ([01:L272–273](../../backend/db/init/01_schema.sql#L272-L273)).

Triggers: `order_items_set_updated_at` ([01:L238–240](../../backend/db/init/01_schema.sql#L238-L240)).

#### `inventory_reservations`

Per-order-line stock reservations and consumption. [04:L74–97](../../backend/db/init/04_20261202_c3_orders.sql#L74-L97)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [04:L75](../../backend/db/init/04_20261202_c3_orders.sql#L75) |
| `order_id` | `uuid` | Yes | FK → `orders.id` / CASCADE | — | [04:L76](../../backend/db/init/04_20261202_c3_orders.sql#L76) |
| `order_item_id` | `uuid` | Yes | UK; FK → `order_items.id` / CASCADE | — | [04:L77](../../backend/db/init/04_20261202_c3_orders.sql#L77) |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory_items.id` / RESTRICT | — | [04:L78](../../backend/db/init/04_20261202_c3_orders.sql#L78) |
| `quantity` | `integer` | Yes | — | `check (quantity > 0)` | [04:L80](../../backend/db/init/04_20261202_c3_orders.sql#L80) |
| `consumed_quantity` | `integer` | Yes | — | `default 0 check (consumed_quantity >= 0 and consumed_quantity <= quantity)` | [04:L83–84](../../backend/db/init/04_20261202_c3_orders.sql#L83-L84) |
| `status` | `reservation_status` | Yes | — | `default 'active'` | [04:L85](../../backend/db/init/04_20261202_c3_orders.sql#L85) |
| `released_at` | `timestamptz` | No | — | — | [04:L86](../../backend/db/init/04_20261202_c3_orders.sql#L86) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [04:L87](../../backend/db/init/04_20261202_c3_orders.sql#L87) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [04:L88](../../backend/db/init/04_20261202_c3_orders.sql#L88) |

Table constraints:
- `unique (order_item_id)` — [04:L91](../../backend/db/init/04_20261202_c3_orders.sql#L91)
- `check ( (status = 'active' and released_at is null) or (status = 'released' and released_at is not null) or (status = 'consumed' and released_at is null and consumed_quantity = quantity) )` — [04:L92–96](../../backend/db/init/04_20261202_c3_orders.sql#L92-L96)

Explicit indexes (in addition to PK/unique indexes): `inventory_reservations_order_id_idx` `(order_id)` ([04:L103–104](../../backend/db/init/04_20261202_c3_orders.sql#L103-L104)); `inventory_reservations_inventory_item_id_idx` `(inventory_item_id)` ([04:L106–107](../../backend/db/init/04_20261202_c3_orders.sql#L106-L107)); `inventory_reservations_status_idx` `(status)` ([04:L109–110](../../backend/db/init/04_20261202_c3_orders.sql#L109-L110)).

Triggers: `inventory_reservations_set_updated_at` ([04:L99–101](../../backend/db/init/04_20261202_c3_orders.sql#L99-L101)).

#### `order_payments`

Individual payments recorded against orders. [04:L121–129](../../backend/db/init/04_20261202_c3_orders.sql#L121-L129)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [04:L122](../../backend/db/init/04_20261202_c3_orders.sql#L122) |
| `order_id` | `uuid` | Yes | FK → `orders.id` / CASCADE | — | [04:L123](../../backend/db/init/04_20261202_c3_orders.sql#L123) |
| `amount` | `numeric(12, 2)` | Yes | — | `check (amount >= 0)` | [04:L124](../../backend/db/init/04_20261202_c3_orders.sql#L124) |
| `received_on` | `date` | Yes | — | — | [04:L125](../../backend/db/init/04_20261202_c3_orders.sql#L125) |
| `notes` | `text` | No | — | — | [04:L126](../../backend/db/init/04_20261202_c3_orders.sql#L126) |
| `recorded_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [04:L127](../../backend/db/init/04_20261202_c3_orders.sql#L127) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [04:L128](../../backend/db/init/04_20261202_c3_orders.sql#L128) |

Explicit indexes (in addition to PK/unique indexes): `order_payments_order_id_idx` `(order_id)` ([04:L131–132](../../backend/db/init/04_20261202_c3_orders.sql#L131-L132)); `order_payments_received_on_idx` `(received_on)` ([04:L134–135](../../backend/db/init/04_20261202_c3_orders.sql#L134-L135)); `order_payments_recorded_by_idx` `(recorded_by)` ([04:L137–138](../../backend/db/init/04_20261202_c3_orders.sql#L137-L138)).

### Shipping

#### `regions`

Global geographic shipping regions. [03:L43–52](../../backend/db/init/03_20261202_c4_shipments.sql#L43-L52)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L44](../../backend/db/init/03_20261202_c4_shipments.sql#L44) |
| `name` | `text` | Yes | UK | `check (btrim(name) <> '')` | [03:L45](../../backend/db/init/03_20261202_c4_shipments.sql#L45) |
| `description` | `text` | No | — | — | [03:L46](../../backend/db/init/03_20261202_c4_shipments.sql#L46) |
| `sort_order` | `integer` | Yes | — | `default 0` | [03:L47](../../backend/db/init/03_20261202_c4_shipments.sql#L47) |
| `is_active` | `boolean` | Yes | — | `default true` | [03:L48](../../backend/db/init/03_20261202_c4_shipments.sql#L48) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L49](../../backend/db/init/03_20261202_c4_shipments.sql#L49) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L50](../../backend/db/init/03_20261202_c4_shipments.sql#L50) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L51](../../backend/db/init/03_20261202_c4_shipments.sql#L51) |

Explicit indexes (in addition to PK/unique indexes): `regions_created_by_idx` `(created_by)` ([03:L58–59](../../backend/db/init/03_20261202_c4_shipments.sql#L58-L59)).

Triggers: `regions_set_updated_at` ([03:L54–56](../../backend/db/init/03_20261202_c4_shipments.sql#L54-L56)).

#### `shipping_methods`

Organization-specific shipping methods by region. [03:L80–92](../../backend/db/init/03_20261202_c4_shipments.sql#L80-L92)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L81](../../backend/db/init/03_20261202_c4_shipments.sql#L81) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [03:L82](../../backend/db/init/03_20261202_c4_shipments.sql#L82) |
| `region_id` | `uuid` | Yes | FK → `regions.id` / RESTRICT | — | [03:L83](../../backend/db/init/03_20261202_c4_shipments.sql#L83) |
| `name` | `text` | Yes | — | `check (btrim(name) <> '')` | [03:L84](../../backend/db/init/03_20261202_c4_shipments.sql#L84) |
| `shipping_type` | `text` | Yes | — | `check (btrim(shipping_type) <> '')` | [03:L85](../../backend/db/init/03_20261202_c4_shipments.sql#L85) |
| `description` | `text` | No | — | — | [03:L86](../../backend/db/init/03_20261202_c4_shipments.sql#L86) |
| `is_active` | `boolean` | Yes | — | `default true` | [03:L87](../../backend/db/init/03_20261202_c4_shipments.sql#L87) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L88](../../backend/db/init/03_20261202_c4_shipments.sql#L88) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L89](../../backend/db/init/03_20261202_c4_shipments.sql#L89) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L90](../../backend/db/init/03_20261202_c4_shipments.sql#L90) |

Table constraints:
- `unique (org_id, name)` — [03:L91](../../backend/db/init/03_20261202_c4_shipments.sql#L91)

Explicit indexes (in addition to PK/unique indexes): `shipping_methods_org_id_idx` `(org_id)` ([03:L98–99](../../backend/db/init/03_20261202_c4_shipments.sql#L98-L99)); `shipping_methods_region_id_idx` `(region_id)` ([03:L100–101](../../backend/db/init/03_20261202_c4_shipments.sql#L100-L101)); `shipping_methods_created_by_idx` `(created_by)` ([03:L102–103](../../backend/db/init/03_20261202_c4_shipments.sql#L102-L103)).

Triggers: `shipping_methods_set_updated_at` ([03:L94–96](../../backend/db/init/03_20261202_c4_shipments.sql#L94-L96)).

#### `shipping_vendors`

Organization-specific carriers and ratings. [03:L107–119](../../backend/db/init/03_20261202_c4_shipments.sql#L107-L119)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L108](../../backend/db/init/03_20261202_c4_shipments.sql#L108) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [03:L109](../../backend/db/init/03_20261202_c4_shipments.sql#L109) |
| `region_id` | `uuid` | Yes | FK → `regions.id` / RESTRICT | — | [03:L110](../../backend/db/init/03_20261202_c4_shipments.sql#L110) |
| `name` | `text` | Yes | — | `check (btrim(name) <> '')` | [03:L111](../../backend/db/init/03_20261202_c4_shipments.sql#L111) |
| `shipping_type` | `text` | Yes | — | `check (btrim(shipping_type) <> '')` | [03:L112](../../backend/db/init/03_20261202_c4_shipments.sql#L112) |
| `rating` | `vendor_rating` | Yes | — | `default 'ok'` | [03:L113](../../backend/db/init/03_20261202_c4_shipments.sql#L113) |
| `is_active` | `boolean` | Yes | — | `default true` | [03:L114](../../backend/db/init/03_20261202_c4_shipments.sql#L114) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L115](../../backend/db/init/03_20261202_c4_shipments.sql#L115) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L116](../../backend/db/init/03_20261202_c4_shipments.sql#L116) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L117](../../backend/db/init/03_20261202_c4_shipments.sql#L117) |

Table constraints:
- `unique (org_id, name)` — [03:L118](../../backend/db/init/03_20261202_c4_shipments.sql#L118)

Explicit indexes (in addition to PK/unique indexes): `shipping_vendors_org_id_idx` `(org_id)` ([03:L125–126](../../backend/db/init/03_20261202_c4_shipments.sql#L125-L126)); `shipping_vendors_region_id_idx` `(region_id)` ([03:L127–128](../../backend/db/init/03_20261202_c4_shipments.sql#L127-L128)); `shipping_vendors_created_by_idx` `(created_by)` ([03:L129–130](../../backend/db/init/03_20261202_c4_shipments.sql#L129-L130)).

Triggers: `shipping_vendors_set_updated_at` ([03:L121–123](../../backend/db/init/03_20261202_c4_shipments.sql#L121-L123)).

#### `shipping_rates`

Effective-dated vendor/method/region rates. [03:L136–149](../../backend/db/init/03_20261202_c4_shipments.sql#L136-L149)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L137](../../backend/db/init/03_20261202_c4_shipments.sql#L137) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [03:L138](../../backend/db/init/03_20261202_c4_shipments.sql#L138) |
| `shipping_vendor_id` | `uuid` | Yes | FK → `shipping_vendors.id` / RESTRICT | — | [03:L139](../../backend/db/init/03_20261202_c4_shipments.sql#L139) |
| `shipping_method_id` | `uuid` | Yes | FK → `shipping_methods.id` / RESTRICT | — | [03:L140](../../backend/db/init/03_20261202_c4_shipments.sql#L140) |
| `region_id` | `uuid` | Yes | FK → `regions.id` / RESTRICT | — | [03:L141](../../backend/db/init/03_20261202_c4_shipments.sql#L141) |
| `rate` | `numeric(12, 2)` | Yes | — | `check (rate >= 0)` | [03:L142](../../backend/db/init/03_20261202_c4_shipments.sql#L142) |
| `effective_from` | `date` | Yes | — | `default current_date` | [03:L143](../../backend/db/init/03_20261202_c4_shipments.sql#L143) |
| `is_active` | `boolean` | Yes | — | `default true` | [03:L144](../../backend/db/init/03_20261202_c4_shipments.sql#L144) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L145](../../backend/db/init/03_20261202_c4_shipments.sql#L145) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L146](../../backend/db/init/03_20261202_c4_shipments.sql#L146) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L147](../../backend/db/init/03_20261202_c4_shipments.sql#L147) |

Table constraints:
- `unique (org_id, shipping_vendor_id, shipping_method_id, region_id, effective_from)` — [03:L148](../../backend/db/init/03_20261202_c4_shipments.sql#L148)

Explicit indexes (in addition to PK/unique indexes): `shipping_rates_org_id_idx` `(org_id)` ([03:L155–156](../../backend/db/init/03_20261202_c4_shipments.sql#L155-L156)); `shipping_rates_vendor_id_idx` `(shipping_vendor_id)` ([03:L157–158](../../backend/db/init/03_20261202_c4_shipments.sql#L157-L158)); `shipping_rates_method_id_idx` `(shipping_method_id)` ([03:L159–160](../../backend/db/init/03_20261202_c4_shipments.sql#L159-L160)); `shipping_rates_region_id_idx` `(region_id)` ([03:L161–162](../../backend/db/init/03_20261202_c4_shipments.sql#L161-L162)); `shipping_rates_created_by_idx` `(created_by)` ([03:L163–164](../../backend/db/init/03_20261202_c4_shipments.sql#L163-L164)).

Triggers: `shipping_rates_set_updated_at` ([03:L151–153](../../backend/db/init/03_20261202_c4_shipments.sql#L151-L153)).

#### `shipments`

Shipment headers, frozen destinations, costs and fulfillment milestones. [01:L157–175](../../backend/db/init/01_schema.sql#L157-L175)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L158](../../backend/db/init/01_schema.sql#L158) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [01:L159](../../backend/db/init/01_schema.sql#L159) |
| `order_id` | `uuid` | Yes | FK → `orders.id` / CASCADE | — | [01:L160](../../backend/db/init/01_schema.sql#L160) |
| `carrier` | `text` | No | — | — | [01:L161](../../backend/db/init/01_schema.sql#L161) |
| `tracking_number` | `text` | No | — | — | [01:L162](../../backend/db/init/01_schema.sql#L162); [03:L313](../../backend/db/init/03_20261202_c4_shipments.sql#L313) |
| `status` | `shipment_status` | Yes | — | `default 'pending'` | [01:L163](../../backend/db/init/01_schema.sql#L163) |
| `shipped_at` | `timestamptz` | No | — | — | [01:L164](../../backend/db/init/01_schema.sql#L164) |
| `estimated_delivery_date` | `date` | No | — | — | [01:L165](../../backend/db/init/01_schema.sql#L165) |
| `delivered_at` | `timestamptz` | No | — | — | [01:L166](../../backend/db/init/01_schema.sql#L166) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L167](../../backend/db/init/01_schema.sql#L167) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L168](../../backend/db/init/01_schema.sql#L168) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L169](../../backend/db/init/01_schema.sql#L169) |
| `destination_address_id` | `uuid` | No | FK → `customer_addresses.id` / SET NULL | — | [03:L282](../../backend/db/init/03_20261202_c4_shipments.sql#L282) |
| `destination_address_line_1` | `text` | No | — | — | [03:L283](../../backend/db/init/03_20261202_c4_shipments.sql#L283) |
| `destination_address_line_2` | `text` | No | — | — | [03:L284](../../backend/db/init/03_20261202_c4_shipments.sql#L284) |
| `destination_city` | `text` | No | — | — | [03:L285](../../backend/db/init/03_20261202_c4_shipments.sql#L285) |
| `destination_state` | `text` | No | — | — | [03:L286](../../backend/db/init/03_20261202_c4_shipments.sql#L286) |
| `destination_postal_code` | `text` | No | — | — | [03:L287](../../backend/db/init/03_20261202_c4_shipments.sql#L287) |
| `destination_region_id` | `uuid` | No | FK → `regions.id` / SET NULL | — | [03:L288](../../backend/db/init/03_20261202_c4_shipments.sql#L288) |
| `shipping_cost` | `numeric(12, 2)` | Yes | — | `default 0 check (shipping_cost >= 0)` | [03:L289](../../backend/db/init/03_20261202_c4_shipments.sql#L289) |
| `payment_received_at` | `timestamptz` | No | — | — | [03:L290](../../backend/db/init/03_20261202_c4_shipments.sql#L290) |
| `reshipment_of_shipment_id` | `uuid` | No | FK → `shipments.id` / SET NULL | — | [03:L291](../../backend/db/init/03_20261202_c4_shipments.sql#L291) |

Table constraints:
- `check ( delivered_at is null or shipped_at is null or delivered_at >= shipped_at )` — [01:L170–174](../../backend/db/init/01_schema.sql#L170-L174)
- `constraint shipments_org_id_tracking_number_key unique (org_id, tracking_number)` — [03:L315](../../backend/db/init/03_20261202_c4_shipments.sql#L315)

Explicit indexes (in addition to PK/unique indexes): `shipments_order_id_idx` `(order_id)` ([01:L275–276](../../backend/db/init/01_schema.sql#L275-L276)); `shipments_status_idx` `(status)` ([01:L278–279](../../backend/db/init/01_schema.sql#L278-L279)); `shipments_org_id_idx` `(org_id)` ([01:L311–312](../../backend/db/init/01_schema.sql#L311-L312)); `shipments_destination_address_id_idx` `(destination_address_id)` ([03:L293–294](../../backend/db/init/03_20261202_c4_shipments.sql#L293-L294)); `shipments_destination_region_id_idx` `(destination_region_id)` ([03:L295–296](../../backend/db/init/03_20261202_c4_shipments.sql#L295-L296)); `shipments_reshipment_of_shipment_id_idx` `(reshipment_of_shipment_id)` ([03:L297–298](../../backend/db/init/03_20261202_c4_shipments.sql#L297-L298)); `shipments_destination_city_idx` `(destination_city)` ([03:L302–303](../../backend/db/init/03_20261202_c4_shipments.sql#L302-L303)); `shipments_shipped_at_idx` `(shipped_at)` ([03:L304–305](../../backend/db/init/03_20261202_c4_shipments.sql#L304-L305)); `shipments_estimated_delivery_date_idx` `(estimated_delivery_date)` ([03:L306–307](../../backend/db/init/03_20261202_c4_shipments.sql#L306-L307)).

Triggers: `shipments_set_updated_at` ([01:L242–244](../../backend/db/init/01_schema.sql#L242-L244)); `shipments_guard_retention` ([03:L366–368](../../backend/db/init/03_20261202_c4_shipments.sql#L366-L368)).

#### `shipment_boxes`

Individual shipment boxes and their shipping arrangements. [03:L178–190](../../backend/db/init/03_20261202_c4_shipments.sql#L178-L190)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L179](../../backend/db/init/03_20261202_c4_shipments.sql#L179) |
| `shipment_id` | `uuid` | Yes | FK → `shipments.id` / CASCADE | — | [03:L180](../../backend/db/init/03_20261202_c4_shipments.sql#L180) |
| `box_number` | `integer` | Yes | — | `check (box_number > 0)` | [03:L181](../../backend/db/init/03_20261202_c4_shipments.sql#L181) |
| `shipping_method_id` | `uuid` | Yes | FK → `shipping_methods.id` / RESTRICT | — | [03:L182](../../backend/db/init/03_20261202_c4_shipments.sql#L182) |
| `shipping_vendor_id` | `uuid` | Yes | FK → `shipping_vendors.id` / RESTRICT | — | [03:L183](../../backend/db/init/03_20261202_c4_shipments.sql#L183) |
| `shipping_cost` | `numeric(12, 2)` | Yes | — | `default 0 check (shipping_cost >= 0)` | [03:L184](../../backend/db/init/03_20261202_c4_shipments.sql#L184) |
| `notes` | `text` | No | — | — | [03:L185](../../backend/db/init/03_20261202_c4_shipments.sql#L185) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L186](../../backend/db/init/03_20261202_c4_shipments.sql#L186) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L187](../../backend/db/init/03_20261202_c4_shipments.sql#L187) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L188](../../backend/db/init/03_20261202_c4_shipments.sql#L188) |

Table constraints:
- `unique (shipment_id, box_number)` — [03:L189](../../backend/db/init/03_20261202_c4_shipments.sql#L189)

Explicit indexes (in addition to PK/unique indexes): `shipment_boxes_shipment_id_idx` `(shipment_id)` ([03:L196–197](../../backend/db/init/03_20261202_c4_shipments.sql#L196-L197)); `shipment_boxes_method_id_idx` `(shipping_method_id)` ([03:L198–199](../../backend/db/init/03_20261202_c4_shipments.sql#L198-L199)); `shipment_boxes_vendor_id_idx` `(shipping_vendor_id)` ([03:L200–201](../../backend/db/init/03_20261202_c4_shipments.sql#L200-L201)); `shipment_boxes_created_by_idx` `(created_by)` ([03:L202–203](../../backend/db/init/03_20261202_c4_shipments.sql#L202-L203)).

Triggers: `shipment_boxes_set_updated_at` ([03:L192–194](../../backend/db/init/03_20261202_c4_shipments.sql#L192-L194)).

#### `shipment_box_items`

Order-line quantities packed into shipment boxes. [03:L217–225](../../backend/db/init/03_20261202_c4_shipments.sql#L217-L225)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L218](../../backend/db/init/03_20261202_c4_shipments.sql#L218) |
| `shipment_box_id` | `uuid` | Yes | FK → `shipment_boxes.id` / CASCADE | — | [03:L219](../../backend/db/init/03_20261202_c4_shipments.sql#L219) |
| `order_item_id` | `uuid` | Yes | FK → `order_items.id` / CASCADE | — | [03:L220](../../backend/db/init/03_20261202_c4_shipments.sql#L220) |
| `quantity` | `integer` | Yes | — | `check (quantity > 0)` | [03:L221](../../backend/db/init/03_20261202_c4_shipments.sql#L221) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L222](../../backend/db/init/03_20261202_c4_shipments.sql#L222) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L223](../../backend/db/init/03_20261202_c4_shipments.sql#L223) |

Table constraints:
- `unique (shipment_box_id, order_item_id)` — [03:L224](../../backend/db/init/03_20261202_c4_shipments.sql#L224)

Explicit indexes (in addition to PK/unique indexes): `shipment_box_items_box_id_idx` `(shipment_box_id)` ([03:L231–232](../../backend/db/init/03_20261202_c4_shipments.sql#L231-L232)); `shipment_box_items_order_item_id_idx` `(order_item_id)` ([03:L233–234](../../backend/db/init/03_20261202_c4_shipments.sql#L233-L234)).

Triggers: `shipment_box_items_set_updated_at` ([03:L227–229](../../backend/db/init/03_20261202_c4_shipments.sql#L227-L229)).

#### `shipment_events`

Shipment status history. [01:L178–187](../../backend/db/init/01_schema.sql#L178-L187)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L179](../../backend/db/init/01_schema.sql#L179) |
| `shipment_id` | `uuid` | Yes | FK → `shipments.id` / CASCADE | — | [01:L180](../../backend/db/init/01_schema.sql#L180) |
| `status` | `shipment_status` | Yes | — | — | [01:L181](../../backend/db/init/01_schema.sql#L181) |
| `location` | `text` | No | — | — | [01:L182](../../backend/db/init/01_schema.sql#L182) |
| `notes` | `text` | No | — | — | [01:L183](../../backend/db/init/01_schema.sql#L183) |
| `occurred_at` | `timestamptz` | Yes | — | `default now()` | [01:L184](../../backend/db/init/01_schema.sql#L184) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L185](../../backend/db/init/01_schema.sql#L185) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L186](../../backend/db/init/01_schema.sql#L186) |

Explicit indexes (in addition to PK/unique indexes): `shipment_events_shipment_time_idx` `(shipment_id, occurred_at desc)` ([01:L281–282](../../backend/db/init/01_schema.sql#L281-L282)).

#### `shipment_loss_damage`

Reported box loss/damage, vendor, cost and linked ticket. [03:L243–256](../../backend/db/init/03_20261202_c4_shipments.sql#L243-L256)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [03:L244](../../backend/db/init/03_20261202_c4_shipments.sql#L244) |
| `shipment_id` | `uuid` | Yes | FK → `shipments.id` / CASCADE | — | [03:L245](../../backend/db/init/03_20261202_c4_shipments.sql#L245) |
| `shipment_box_id` | `uuid` | No | FK → `shipment_boxes.id` / SET NULL | — | [03:L246](../../backend/db/init/03_20261202_c4_shipments.sql#L246) |
| `problem_type` | `shipment_loss_damage_type` | Yes | — | — | [03:L247](../../backend/db/init/03_20261202_c4_shipments.sql#L247) |
| `description` | `text` | Yes | — | `check (btrim(description) <> '')` | [03:L248](../../backend/db/init/03_20261202_c4_shipments.sql#L248) |
| `shipping_vendor_id` | `uuid` | Yes | FK → `shipping_vendors.id` / RESTRICT | — | [03:L249](../../backend/db/init/03_20261202_c4_shipments.sql#L249) |
| `cost` | `numeric(12, 2)` | Yes | — | `check (cost >= 0)` | [03:L250](../../backend/db/init/03_20261202_c4_shipments.sql#L250) |
| `ticket_id` | `uuid` | No | FK → `trouble_tickets.id` / SET NULL | — | [03:L251](../../backend/db/init/03_20261202_c4_shipments.sql#L251) |
| `reported_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [03:L252](../../backend/db/init/03_20261202_c4_shipments.sql#L252) |
| `reported_at` | `timestamptz` | Yes | — | `default now()` | [03:L253](../../backend/db/init/03_20261202_c4_shipments.sql#L253) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [03:L254](../../backend/db/init/03_20261202_c4_shipments.sql#L254) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [03:L255](../../backend/db/init/03_20261202_c4_shipments.sql#L255) |

Explicit indexes (in addition to PK/unique indexes): `shipment_loss_damage_shipment_id_idx` `(shipment_id)` ([03:L262–263](../../backend/db/init/03_20261202_c4_shipments.sql#L262-L263)); `shipment_loss_damage_box_id_idx` `(shipment_box_id)` ([03:L264–265](../../backend/db/init/03_20261202_c4_shipments.sql#L264-L265)); `shipment_loss_damage_vendor_id_idx` `(shipping_vendor_id)` ([03:L266–267](../../backend/db/init/03_20261202_c4_shipments.sql#L266-L267)); `shipment_loss_damage_ticket_id_idx` `(ticket_id)` ([03:L268–269](../../backend/db/init/03_20261202_c4_shipments.sql#L268-L269)); `shipment_loss_damage_reported_by_idx` `(reported_by)` ([03:L270–271](../../backend/db/init/03_20261202_c4_shipments.sql#L270-L271)).

Triggers: `shipment_loss_damage_set_updated_at` ([03:L258–260](../../backend/db/init/03_20261202_c4_shipments.sql#L258-L260)).

### Trouble tickets

#### `trouble_tickets`

Internal or customer-reported problems, sources, lifecycle and resolution. [01:L189–204](../../backend/db/init/01_schema.sql#L189-L204)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [01:L190](../../backend/db/init/01_schema.sql#L190) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / RESTRICT | — | [01:L191](../../backend/db/init/01_schema.sql#L191) |
| `ticket_number` | `bigint` | Yes | UK | `generated always as identity` | [01:L192](../../backend/db/init/01_schema.sql#L192) |
| `order_id` | `uuid` | No | FK → `orders.id` / SET NULL | — | [01:L193](../../backend/db/init/01_schema.sql#L193) |
| `shipment_id` | `uuid` | No | FK → `shipments.id` / SET NULL | — | [01:L194](../../backend/db/init/01_schema.sql#L194) |
| `title` | `text` | Yes | — | `check (btrim(title) <> '')` | [01:L195](../../backend/db/init/01_schema.sql#L195) |
| `description` | `text` | Yes | — | `check (btrim(description) <> '')` | [01:L196](../../backend/db/init/01_schema.sql#L196) |
| `priority` | `ticket_priority` | Yes | — | `default 'medium'` | [01:L197](../../backend/db/init/01_schema.sql#L197) |
| `status` | `ticket_status` | Yes | — | `default 'open'` | [01:L198](../../backend/db/init/01_schema.sql#L198) |
| `created_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L199](../../backend/db/init/01_schema.sql#L199) |
| `assigned_to` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [01:L200](../../backend/db/init/01_schema.sql#L200) |
| `resolved_at` | `timestamptz` | No | — | — | [01:L201](../../backend/db/init/01_schema.sql#L201) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [01:L202](../../backend/db/init/01_schema.sql#L202) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [01:L203](../../backend/db/init/01_schema.sql#L203) |
| `reporter_kind` | `text` | Yes | — | `default 'internal' check (reporter_kind in ('internal', 'customer'))` | [05:L19–20](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L19-L20) |
| `reporter_name` | `text` | No | — | `check (btrim(reporter_name) <> '')` | [05:L21](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L21) |
| `customer_id` | `uuid` | No | FK → `customers.id` / SET NULL | — | [05:L22](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L22) |
| `problem_type` | `text` | Yes | — | `default 'General' check (btrim(problem_type) <> '')` | [05:L23](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L23) |
| `typical_problem_id` | `uuid` | No | FK → `ticket_typical_problems.id` / SET NULL | — | [05:L24](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L24) |
| `reported_on` | `date` | Yes | — | `default (now() at time zone 'UTC')::date` | [05:L25](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L25) |
| `detected_on` | `date` | No | — | — | [05:L26](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L26) |
| `resolution` | `text` | No | — | — | [05:L27](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L27) |
| `source_module` | `text` | Yes | — | `default 'manual' check (source_module in ('manual', 'order_entry', 'inventory', 'shipment_tracking'))` | [05:L28–29](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L28-L29) |
| `inventory_movement_id` | `uuid` | No | UK; FK → `inventory_movements.id` / SET NULL | — | [05:L30](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L30) |
| `shortage_lines` | `jsonb` | No | — | — | [05:L31](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L31) |

Table constraints:
- `constraint trouble_tickets_customer_reporter_name check (reporter_kind <> 'customer' or reporter_name is not null)` — [05:L32–33](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L32-L33)

Explicit indexes (in addition to PK/unique indexes): `trouble_tickets_status_idx` `(status)` ([01:L284–285](../../backend/db/init/01_schema.sql#L284-L285)); `trouble_tickets_order_id_idx` `(order_id)` ([01:L287–288](../../backend/db/init/01_schema.sql#L287-L288)); `trouble_tickets_shipment_id_idx` `(shipment_id)` ([01:L290–291](../../backend/db/init/01_schema.sql#L290-L291)); `trouble_tickets_assigned_to_idx` `(assigned_to)` ([01:L293–294](../../backend/db/init/01_schema.sql#L293-L294)); `trouble_tickets_org_id_idx` `(org_id)` ([01:L314–315](../../backend/db/init/01_schema.sql#L314-L315)); `trouble_tickets_org_reported_idx` `(org_id, reported_on)` ([05:L53](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L53)); `trouble_tickets_customer_id_idx` `(customer_id)` ([05:L54](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L54)); `trouble_tickets_typical_problem_id_idx` `(typical_problem_id)` ([05:L55](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L55)).

Triggers: `trouble_tickets_set_updated_at` ([01:L246–248](../../backend/db/init/01_schema.sql#L246-L248)); `trouble_tickets_record_status` ([09:L80–82](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L80-L82)).

#### `ticket_typical_problems`

Organization-maintained typical problem names. [05:L4–9](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L4-L9)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [05:L5](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L5) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / CASCADE | — | [05:L6](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L6) |
| `name` | `text` | Yes | — | `check (btrim(name) <> '')` | [05:L7](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L7) |

Table constraints:
- `unique (org_id, name)` — [05:L8](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L8)

#### `ticket_recommended_actions`

Recommended actions associated with each typical problem. [05:L11–16](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L11-L16)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `uuid` | Yes | PK | `default gen_random_uuid()` | [05:L12](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L12) |
| `problem_id` | `uuid` | Yes | FK → `ticket_typical_problems.id` / CASCADE | — | [05:L13](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L13) |
| `action` | `text` | Yes | — | `check (btrim(action) <> '')` | [05:L14](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L14) |

Table constraints:
- `unique (problem_id, action)` — [05:L15](../../backend/db/init/05_20261202_c5_trouble_tickets.sql#L15)

#### `ticket_status_history`

Ticket status transition history used for reporting. [09:L28–35](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L28-L35)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `id` | `bigint` | Yes | PK | `generated always as identity` | [09:L29](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L29) |
| `ticket_id` | `uuid` | Yes | FK → `trouble_tickets.id` / CASCADE | — | [09:L30](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L30) |
| `org_id` | `uuid` | Yes | FK → `organizations.id` / CASCADE | — | [09:L31](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L31) |
| `from_status` | `ticket_status` | No | — | — | [09:L32](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L32) |
| `to_status` | `ticket_status` | Yes | — | — | [09:L33](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L33) |
| `changed_at` | `timestamptz` | Yes | — | `default now()` | [09:L34](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L34) |

Explicit indexes (in addition to PK/unique indexes): `ticket_status_history_org_id_changed_at_idx` `(org_id, changed_at)` ([09:L37–38](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L37-L38)); `ticket_status_history_ticket_id_idx` `(ticket_id)` ([09:L40–41](../../backend/db/init/09_20261202_c6_ticket_status_history.sql#L40-L41)).

### Organization settings

#### `help_content`

Organization-specific contextual help overrides. [06:L20–32](../../backend/db/init/06_20261202_c6_help_content.sql#L20-L32)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `org_id` | `uuid` | Yes | PK; FK → `organizations.id` / CASCADE | — | [06:L21](../../backend/db/init/06_20261202_c6_help_content.sql#L21) |
| `help_key` | `text` | Yes | PK | `check (help_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(help_key) <= 100)` | [06:L24–25](../../backend/db/init/06_20261202_c6_help_content.sql#L24-L25) |
| `body` | `text` | Yes | — | `check (btrim(body) <> '' and char_length(body) <= 2000)` | [06:L26–27](../../backend/db/init/06_20261202_c6_help_content.sql#L26-L27) |
| `updated_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [06:L28](../../backend/db/init/06_20261202_c6_help_content.sql#L28) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [06:L29](../../backend/db/init/06_20261202_c6_help_content.sql#L29) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [06:L30](../../backend/db/init/06_20261202_c6_help_content.sql#L30) |

Table constraints:
- `primary key (org_id, help_key)` — [06:L31](../../backend/db/init/06_20261202_c6_help_content.sql#L31)

Triggers: `help_content_set_updated_at` ([06:L34–36](../../backend/db/init/06_20261202_c6_help_content.sql#L34-L36)).

#### `value_list_items`

Organization-specific field value lists and display order. [07:L18–29](../../backend/db/init/07_20261202_c6_value_lists.sql#L18-L29)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `org_id` | `uuid` | Yes | PK; FK → `organizations.id` / CASCADE | — | [07:L19](../../backend/db/init/07_20261202_c6_value_lists.sql#L19) |
| `list_key` | `text` | Yes | PK | `check (list_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(list_key) <= 100)` | [07:L21–22](../../backend/db/init/07_20261202_c6_value_lists.sql#L21-L22) |
| `value` | `text` | Yes | PK | `check (btrim(value) <> '' and char_length(value) <= 100)` | [07:L23–24](../../backend/db/init/07_20261202_c6_value_lists.sql#L23-L24) |
| `sort_order` | `integer` | Yes | — | `check (sort_order >= 0)` | [07:L25](../../backend/db/init/07_20261202_c6_value_lists.sql#L25) |
| `updated_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [07:L26](../../backend/db/init/07_20261202_c6_value_lists.sql#L26) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [07:L27](../../backend/db/init/07_20261202_c6_value_lists.sql#L27) |

Table constraints:
- `primary key (org_id, list_key, value)` — [07:L28](../../backend/db/init/07_20261202_c6_value_lists.sql#L28)

Explicit indexes (in addition to PK/unique indexes): `value_list_items_org_id_list_key_sort_order_idx` `(org_id, list_key, sort_order)` ([07:L31–32](../../backend/db/init/07_20261202_c6_value_lists.sql#L31-L32)).

#### `validation_settings`

Organization-specific numeric validation overrides. [08:L18–28](../../backend/db/init/08_20261202_c6_validation_settings.sql#L18-L28)

| Column | Type | Required | Keys / FK target / delete | Default, generation, checks | SQL |
| --- | --- | :---: | --- | --- | --- |
| `org_id` | `uuid` | Yes | PK; FK → `organizations.id` / CASCADE | — | [08:L19](../../backend/db/init/08_20261202_c6_validation_settings.sql#L19) |
| `setting_key` | `text` | Yes | PK | `check (setting_key ~ '^[a-z0-9_-]+(\.[a-z0-9_-]+)*$' and char_length(setting_key) <= 100)` | [08:L21–22](../../backend/db/init/08_20261202_c6_validation_settings.sql#L21-L22) |
| `value` | `numeric(14, 2)` | Yes | — | `check (value >= 0)` | [08:L23](../../backend/db/init/08_20261202_c6_validation_settings.sql#L23) |
| `updated_by` | `uuid` | No | FK → `profiles.id` / SET NULL | — | [08:L24](../../backend/db/init/08_20261202_c6_validation_settings.sql#L24) |
| `created_at` | `timestamptz` | Yes | — | `default now()` | [08:L25](../../backend/db/init/08_20261202_c6_validation_settings.sql#L25) |
| `updated_at` | `timestamptz` | Yes | — | `default now()` | [08:L26](../../backend/db/init/08_20261202_c6_validation_settings.sql#L26) |

Table constraints:
- `primary key (org_id, setting_key)` — [08:L27](../../backend/db/init/08_20261202_c6_validation_settings.sql#L27)

Triggers: `validation_settings_set_updated_at` ([08:L30–32](../../backend/db/init/08_20261202_c6_validation_settings.sql#L30-L32)).

## 4. Enums

| Enum | Allowed values (declaration order) | SQL |
| --- | --- | --- |
| `user_role` | `admin`, `member` | [01:L14](../../backend/db/init/01_schema.sql#L14) |
| `order_status` | `pending`, `processing`, `ready_to_ship`, `shipped`, `delivered`, `cancelled` | [01:L16–23](../../backend/db/init/01_schema.sql#L16-L23) |
| `shipment_status` | `pending`, `packed`, `shipped`, `in_transit`, `delivered`, `delayed`, `cancelled` | [01:L25–33](../../backend/db/init/01_schema.sql#L25-L33) |
| `ticket_priority` | `low`, `medium`, `high`, `urgent` | [01:L35–40](../../backend/db/init/01_schema.sql#L35-L40) |
| `ticket_status` | `open`, `in_progress`, `resolved`, `closed` | [01:L42–47](../../backend/db/init/01_schema.sql#L42-L47) |
| `customer_status` | `preferred`, `ok`, `shaky` | [02:L29](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L29) |
| `customer_address_kind` | `shipping`, `billing` | [02:L32](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L32) |
| `inventory_movement_type` | `receipt`, `shipment`, `adjustment` | [02:L35–39](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L35-L39) |
| `inventory_disposition` | `shipped`, `defective`, `spoilage` | [02:L43–47](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L43-L47) |
| `planned_receipt_status` | `planned`, `received`, `cancelled` | [02:L50–54](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L50-L54) |
| `vendor_rating` | `preferred`, `ok`, `poor` | [03:L30](../../backend/db/init/03_20261202_c4_shipments.sql#L30) |
| `shipment_loss_damage_type` | `lost`, `damaged` | [03:L33](../../backend/db/init/03_20261202_c4_shipments.sql#L33) |
| `reservation_status` | `active`, `released`, `consumed` | [04:L72](../../backend/db/init/04_20261202_c3_orders.sql#L72) |

`reporter_kind` and `source_module` are checked text columns, not additional enums. The C5 migration retains the four database ticket statuses; the application presents `in_progress` as Being worked and treats legacy `resolved` as Closed.

## 5. Important database behavior and limitations

- **Tenancy:** `org_id` identifies organization ownership. Inventory items, flavors, sizes, receipts, movements and regions are global supplier/reference data; child records without `org_id` scope through their parents. Most FKs are single-column and do not themselves enforce matching organization IDs. Local SQL has no RLS policies; API authorization is a separate concern. [Baseline](../../backend/db/init/01_schema.sql) · [C1](../../backend/db/init/02_20261202_c1_schema_expansion.sql) · [C4](../../backend/db/init/03_20261202_c4_shipments.sql).
- **Inventory:** `quantity_available` is generated from on-hand minus committed. `apply_inventory_movement()` updates the balance and inserts the ledger record; `receive_planned_receipt()` locks and converts a planned receipt. Direct writes are not forced through these functions by a trigger. The receipt CHECK can accept a NULL `received_quantity` in its received branch, and the shipment movement CHECK can accept a NULL disposition; the functions enforce the stricter write rules. [C1, functions and checks](../../backend/db/init/02_20261202_c1_schema_expansion.sql#L277-L535).
- **Shipment retention:** `guard_shipment_retention()` blocks deletion until 30 days past the later of delivery and payment; missing milestones also block deletion. It applies to deletes reached by an order cascade. Tracking numbers are now unique per organization, not globally. [C4](../../backend/db/init/03_20261202_c4_shipments.sql#L312-L370).
- **Orders:** reservations track consumed quantity and release state; the per-line unique key allows at most one reservation for each order item. Totals and payment milestones are stored, not generated columns. [C3](../../backend/db/init/04_20261202_c3_orders.sql).
- **C5 tickets:** customer reports require a non-null, nonblank reporter name; a customer FK is optional. `reporter_name` is a stored source name, distinct from the creator FK. `shortage_lines` is JSONB, not a foreign-key relationship. A unique nullable `inventory_movement_id` prevents multiple tickets referencing the same movement. The `inventory_removal_opens_ticket` trigger automatically inserts a ticket for negative defect/spoilage adjustments, using the movement actor’s organization, and rejects those movements when no reporting user exists. Shipment loss/damage records link to tickets through `shipment_loss_damage.ticket_id`; the order and shipment flows are application-driven rather than SQL triggers. The C5 SQL derives default and automatic report dates in UTC. [C5](../../backend/db/init/05_20261202_c5_trouble_tickets.sql).
- **C6 configuration:** help, value list and validation tables hold overrides rather than default content. Admin-only writes and valid setting ranges beyond the listed checks are application concerns. [06](../../backend/db/init/06_20261202_c6_help_content.sql) · [07](../../backend/db/init/07_20261202_c6_value_lists.sql) · [08](../../backend/db/init/08_20261202_c6_validation_settings.sql).
- **C6 history:** an AFTER INSERT/UPDATE OF status trigger records the initial status and later changes. The initial time is reported-date midnight UTC; closing uses `resolved_at` when present, and subsequent timestamps never precede the previous change. Earlier tickets are backfilled from reported date and current status, so their intermediate history is not guaranteed to be complete. [09](../../backend/db/init/09_20261202_c6_ticket_status_history.sql).
- **Timestamps:** `set_updated_at()` refreshes timestamps on tables with its update trigger. Movement and shipment event ledgers are intended as append-only; that convention does not by itself prohibit all direct SQL updates. [01](../../backend/db/init/01_schema.sql#L206-L248).

## 6. Local PostgreSQL vs. historical Supabase

The project moved off Supabase under [DEC-005](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/meeting-notes/DECISIONS.md#L155-L173). The historical migration was removed from the working tree; its contents were recovered from the Git history included in the upload. This comparison distinguishes the baseline port from the later #15 changes.

| Area | Historical Supabase | Local PostgreSQL | SQL references |
| --- | --- | --- | --- |
| Authentication | Managed `auth.users`; `profiles.id` references it with `CASCADE`. | Self-managed `public.users` with password hashes; `profiles.id` references it with `CASCADE`. New `sessions` table with a cascading user FK. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L39-L47); [local](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L49-L84) |
| Profile creation | Trigger on `auth.users` creates a profile; migration backfills existing accounts. | The Auth trigger/backfill is removed; local account creation and development seeding insert profiles in the same transaction as users, per schema comments. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L191-L228); [local](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L1-L10) |
| Organizations and invitations | Neither table exists; no `org_id` on shared tables. | Adds `organizations`, `invitations`, and required `org_id` on profiles, customers, orders, shipments and tickets. Organization deletion is restricted for those tables and cascades to invitations. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L39-L149); [local](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L67-L204) |
| Row-level security | RLS enabled on all eight public tables; no policies are defined in this migration. | RLS omitted; backend API handles access control, per schema comments. | [Supabase](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L276-L285); [local](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L1-L10) |
| Triggers and indexes | Seven timestamp triggers and the shared lookup indexes. | Preserves these, adds an organization timestamp trigger plus indexes on `sessions.user_id` and six organization FKs. | [Supabase triggers](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L151-L189); [Supabase indexes](https://github.com/aacayanan/cookies-n-cream/blob/59b7e4132db963c87f86b378c93dca85fa89a244/supabase/migrations/20261024000000_initial_schema.sql#L230-L274); [local triggers](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L206-L248); [local indexes](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/01_schema.sql#L296-L315) |
| #15 expansion | Not present in this historical migration. | Adds five tables, five enums, customer status and addresses, product references, stock counters, retirement fields, receipt and movement functions. | [Expansion SQL](https://github.com/aacayanan/cookies-n-cream/blob/1272e27/backend/db/init/02_20261202_c1_schema_expansion.sql) |

The baseline keeps the five historical enum definitions and the shared column constraints, defaults, generated values and FK delete behavior, except for the authentication target and additional tenancy columns described above.

The local baseline was followed by these additional changes (none are present in the historical Supabase migration):

| Migration | Meaningful changes |
| --- | --- |
| [03 — C4](../../backend/db/init/03_20261202_c4_shipments.sql) | Regions, shipping methods/vendors/rates, boxes and box items, loss/damage reports; frozen shipment destinations, costs, payment milestone, reshipment link, per-org tracking uniqueness and retention trigger. |
| [04 — C3](../../backend/db/init/04_20261202_c3_orders.sql) | Order shipping/date/cost/payment fields, reservations and payments. |
| [05 — C5](../../backend/db/init/05_20261202_c5_trouble_tickets.sql) | Ticket reporter/source/problem/date/resolution fields, problem guide and actions, inventory trigger. |
| [06–09 — C6](../../backend/db/init/) | Contextual help overrides, value lists, validation settings and ticket status history. |
| [10 — inventory flavor images](../../backend/db/init/10_20261203_inventory_flavor_images.sql) | Adds the optional `product_flavors.image_key` filename for the inventory flavor cards. |

## 7. Historical baseline (before #15)

This is a historical reference only, not the current schema. It contains 12 tables, 23 foreign keys and 5 enums. [Baseline SQL](../../backend/db/init/01_schema.sql) · [Baseline image](erDiagramBaseline.png).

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
