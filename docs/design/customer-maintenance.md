# Notice: the formatting changed and messed up the look from when I was editing on notepad to github, so to see what's intended, just download the raw file for now.

# Customer Maintenance: Wireframes and States

**Scope:** customer list/search, create, edit/view. Assumptions, marked **\[A]**, and listed in Open Questions.

## 

## 1\. Flow


List --search--> Filtered list --no matches--> "No results"
List/Filtered --New--> Create form --Save--> Detail
List/Filtered --click row--> Detail --Edit--> Edit form --Save--> Detail
Create/Edit --Save invalid--> Validation errors (stay on form)
Create/Edit --Save fails--> Server error (stay on form, data kept)
Create --Cancel--> List        Edit --Cancel--> Detail
(Cancel with unsaved changes asks: Keep editing / Discard)


## 

## 2\. List and search


+----------------------------------------------------------+
| Customers                              \[ + New customer ] |
| Search by name: \[ O%-Bri\_\_\_\_\_\_\_\_\_ ] \[Search] \[Clear]      |
| Wildcards: % = any characters (syntax TBC, see Q1)        |
|-----------------------------------------------------------|
| Name                  | Status    | Billing city | Ship city
| O'Neil-Brian, Jane    | preferred | San Diego    | San Diego
| Smith-Jones, Alex     | OK        | Austin       | Dallas
| Rivera, Sam           | shaky     | Denver       | Denver
+----------------------------------------------------------+


* Click a name to open the detail view.
* Status is shown as text (color is optional extra, never the only signal).
* **\[A]** Sorted by last name, search runs on Enter/Search button, columns as shown.
* "New customer" hidden for roles without permission (B1).

## 

## 3\. Create / edit form


+----------------------------------------------------------+
| New customer   (Edit customer when editing)              |
| First name \*  \[ \_\_\_\_\_\_\_\_\_\_\_\_ ]                           |
| Last name \*   \[ \_\_\_\_\_\_\_\_\_\_\_\_ ]  (hyphens OK)             |
| Status \*      ( ) preferred  ( ) OK  ( ) shaky           |
|                                                          |
| Billing address                                          |
|  Street \* \[ \_\_\_\_\_\_\_\_\_\_\_\_\_\_ ]  City \* \[ \_\_\_\_\_\_\_\_ ]        |
|  State \* \[ \_\_\_\_ ]  Postal code \* \[ \_\_\_\_\_ ]               |
|                                                          |
| Shipping address   \[x] Same as billing                   |
|  Street \* \[ \_\_\_\_\_\_\_\_\_\_\_\_\_\_ ]  City \* \[ \_\_\_\_\_\_\_\_ ]        |
|  State \* \[ \_\_\_\_ ]  Postal code \* \[ \_\_\_\_\_ ]               |
|                                                          |
|                         \[ Cancel ]  \[ Save customer ]    |
+----------------------------------------------------------+


* Detail view is the same data, read-only, with \[Edit] and \[Back].
* **\[A]** Address sub-fields (street, city, state, postal code) and the "Same as billing" checkbox are my assumptions. Billing and shipping are always stored separately.
* Edit is the same form with values prefilled; buttons are Cancel / Save changes.

## 

## 4\. Validation, save, cancel



* **Required:** First name, last name, status, all address fields.
* **When:** errors show when leaving a field and on Save. Server validation is the final authority and its errors are shown on the matching fields.
* **Save:** button shows "Saving..." and is disabled. Success goes to the detail view with a "Customer saved" message. Invalid or failed saves stay on the form, nothing typed is lost.
* **Cancel:** no changes = leave right away. Unsaved changes = confirm dialog (Keep editing is default, Discard leaves). Cancel never writes to the server.

## 

## 5\. States



|State|What the user sees|
|-|-|
|**Loading**|"Loading customers..." with placeholder rows. Data-changing buttons disabled.|
|**Empty** (no customers)|"No customers yet. Add your first customer." with \[+ New customer] (button omitted if no permission). Search hidden.|
|**Search, no results**|"No customers match" with \[Clear search]. Search text stays in the box.|
|**Validation error**|Summary at top ("3 problems: First name is required...") linking to each field, plus an inline message on each bad field. Save blocked until fixed.|
|**Server error**|"We couldn't save this customer. Your changes have not been lost." with \[Try again] \[Cancel]. Same pattern for failed list/detail load, with \[Back to list]. No raw error text shown.|

## 

## 6\. Keyboard and focus



* **List:** New customer button, search box, Search, Clear, then each row's name link. Enter in the search box runs the search.
* **Form:** First name, Last name, Status (arrow keys inside the group), billing fields, "Same as billing", shipping fields (skipped while disabled), Cancel, Save.
* **Focus rules:**

  * Failed Save moves focus to the error summary; each summary item jumps to its field.
  * Discard dialog traps focus, starts on "Keep editing", Escape closes it.
  * After a successful save, focus goes to the detail heading.
  * After Cancel, focus returns to the control that opened the form.

## 

## 7\. Accessibility concerns



* Don't rely on color for status or errors; use text and icons.
* Wrap billing and shipping in labeled groups ('fieldset'/'legend') so identical field names ("Street") aren't ambiguous.
* Rows need a real link or button, not just a clickable table row.
* Announce loading, "saved", and "no results" via live regions.
* Show the wildcard syntax as visible text linked to the search input.
* Don't let masks or auto-capitalization change hyphenated or apostrophe names.
* Use standard autocomplete tokens so billing and shipping don't cross-fill.
* Meet WCAG AA contrast; keep touch targets large enough.

## 

## 8\. Open questions and assumptions



|#|Question|
|-|-|
|Q1|Name structure: just first/last, or also middle name, suffix, business name?|
|Q2|Default status for new customers?|
|Q3|Address sub-fields and country: does #15 split the address, or keep one block per address?|
|Q4|Can customers be deleted? #16 mentions delete only under permissions. Hard delete or archive? There is no "inactive" status.|
|Q5|Duplicate customer warning (same name and address)? Not required, not designed.|
|Q6|After a successful create, land on detail (assumed) or the list?|



**Assumptions \[A]:** address sub-fields, "Same as billing" checkbox, list columns and sort, search on submit, create lands on detail, and role-based hiding of 

New/Edit (server enforces, pending B1).

