import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import AppLayout from "./components/AppLayout";
import Home from "./pages/Home";
import Login from "./pages/Login";
import AcceptInvite from "./pages/AcceptInvite";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import Customers from "./pages/Customers";
import CustomerNew from "./pages/CustomerNew";
import CustomerDetail from "./pages/CustomerDetail";
import Orders from "./pages/Orders";
import OrderNew from "./pages/OrderNew";
import OrderDetail from "./pages/OrderDetail";
import Inventory from "./pages/Inventory";
import Shipments from "./pages/Shipments";
import ShipmentNew from "./pages/ShipmentNew";
import ShipmentDetail from "./pages/ShipmentDetail";
import ShipmentReports from "./pages/ShipmentReports";
import ShippingSettings from "./pages/ShippingSettings";
import ValidationSettings from "./pages/ValidationSettings";
import TroubleTickets from "./pages/TroubleTickets";
import Reports from "./pages/Reports";
import OutstandingInvoices from "./pages/OutstandingInvoices";
import InventoryDisposition from "./pages/InventoryDisposition";
import TicketReports from "./pages/TicketReports";
import Account from "./pages/Account";
import InviteUsers from "./pages/InviteUsers";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public: landing page and auth flow */}
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        {/* Signup is retired (DEC-003): accounts are created by invitation. */}
        <Route path="/signup" element={<Navigate to="/login" replace />} />
        <Route path="/accept-invite" element={<AcceptInvite />} />
        <Route path="/onboarding" element={<Onboarding />} />

        {/* App section: AppLayout renders the sidebar and redirects
            unauthenticated visitors to /login */}
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/customers" element={<Customers />} />
          <Route path="/customers/new" element={<CustomerNew />} />
          <Route path="/customers/:id" element={<CustomerDetail />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/orders/new" element={<OrderNew />} />
          <Route path="/orders/:id" element={<OrderDetail />} />
          <Route path="/inventory" element={<Inventory />} />
          <Route path="/shipments" element={<Shipments />} />
          <Route path="/shipments/new" element={<ShipmentNew />} />
          <Route path="/shipments/reports" element={<ShipmentReports />} />
          <Route path="/shipments/:id" element={<ShipmentDetail />} />
          <Route path="/trouble-tickets" element={<TroubleTickets />} />
          {/* Admin-only: the sidebar entry is hidden for members, but the
              backend enforces the role on every request regardless. */}
          <Route path="/invitations" element={<InviteUsers />} />
          <Route path="/shipping-settings" element={<ShippingSettings />} />
          <Route
            path="/validation-settings"
            element={<ValidationSettings />}
          />
          {/* Reports: reachable from the dashboard quick action; no sidebar entry yet */}
          <Route path="/reports" element={<Reports />} />
          <Route
            path="/reports/outstanding-invoices"
            element={<OutstandingInvoices />}
          />
          <Route
            path="/reports/inventory-disposition"
            element={<InventoryDisposition />}
          />
          <Route path="/reports/tickets" element={<TicketReports />} />
          <Route path="/account" element={<Account />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;