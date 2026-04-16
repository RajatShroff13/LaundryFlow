# LaundryFlow - Flask + SQL Server Laundry Management

A Flask-based laundry management system with admin and customer workflows. Features include an admin panel, customer balances, cart and checkout, order management, revenue reporting, and a database explorer.

- Tech: Python, Flask, pyodbc, SQL Server
- Templating: Jinja2
- Data store: SQL Server

---

## Project Overview

LaundryFlow provides two primary user roles:

- ADMIN/MANAGER: Full access to admin features (dashboard, orders, revenue, DB explorer, etc.)
- CUSTOMER: Everyday user access (browse services, add to cart, checkout, balance, etc.)

The app implements standard e-commerce flows (service catalog, cart, checkout) and administrative tools (order management, revenue charts, database exploration).

---

## Tech Stack

- Backend: Flask
- Database: SQL Server (via pyodbc)
- ORM/Querying: Direct SQL through pyodbc (no ORM)
- Environment: Python, dotenv for environment variables
- Frontend: Bootstrap, Font Awesome

---

## Features

- Admin panel with dashboards, revenue reporting, and customer balances
- Real-time balance view for customers and top-up capabilities (admin and customer)
- Shopping cart and checkout with balance deduction
- Order management (status updates, item status, history)
- Revenue reports with charts (trend, delivery, category)
- Database Explorer to browse and modify SQL Server tables
- User authentication (login, registration) and role-based access

---

## Quick Start

> Prerequisites:
> - Python 3.x
> - SQL Server (local or remote) with the required schema
> - ODBC Driver for SQL Server installed (e.g., "ODBC Driver 17 for SQL Server")

### 1) Install Dependencies

Create a virtual environment and install dependencies:

```
python -m venv venv
source venv/bin/activate  # on Windows use: venv\Scripts\activate
pip install Flask pyodbc python-dotenv
```

Optional: pin versions in a `requirements.txt` if you prefer.

### 2) Environment Configuration

Create a `.env` file (or set environment variables). Required variables:

```
# .env
SESSION_SECRET=your-secret-key
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_SERVER=localhost\SQLEXPRESS
DB_NAME=Laundry_Management
DB_TRUSTED_CONNECTION=yes
DB_UID=
DB_PWD=
```

If you’re using SQL Server authentication, fill `DB_UID` and `DB_PWD`.

Sample `.env.template` is useful as a starting point.

### 3) Database Setup

The project expects a SQL Server database with the schema used by the app. SQL scripts are in the project’s sql folder (as noted in the project outline). Typical steps:

- Create database: Laundry_Management
- Run schema creation scripts (tables: User_Login, User_Role, Customer, Customer_Account, Laundry_Order, Order_Item, Delivery_Option, etc.)
- Seed reference data (order statuses, item statuses, transaction types, etc.)

If your environment uses a different schema, adjust queries accordingly.

### 4) Run the App

Set the FLASK_APP and run (or run directly with Python):

```
export FLASK_APP=app.py
export FLASK_ENV=development  # optional for debugging
python app.py
```

The app will start on port 5000 by default (you can set `PORT` in the environment if you prefer).

---

## Project Structure

- `templates/` - Jinja2 HTML templates:
  - `admin_panel.html`, `balance.html`, `base.html`, `cart.html`, `checkout.html`, `dashboard.html`, `db_explorer.html`, `login.html`, `orders.html`, `orders_management.html`, `order_detail.html`, `revenue.html`, `services.html`, etc.
- `static/` - CSS/JS assets (Bootstrap, FontAwesome, custom CSS/JS)
- `app.py` - Main Flask application with routes and business logic
- `sql/` - SQL Server schema and seed scripts
- `.env` - Environment configuration (not tracked by Git if you add to .gitignore)

---

## Routes and Access (Overview)

> Note: Access controls are implemented via decorators like `login_required`, `admin_required`, and `customer_required`.

- Public
  - `GET /login` – Show login form
  - `POST /login` – Process login
  - `GET /register` – Show registration form
  - `POST /register` – Create new customer
- Customer
  - `GET /dashboard` – Customer dashboard (redirects to services if customer)
  - `GET /services` – Browse services
  - `POST /cart/add` – Add item to cart
  - `GET /cart` – View cart
  - `GET /cart/remove/<index>` – Remove item
  - `GET/POST /checkout` – Checkout flow (balance check, place order)
  - `GET/POST /balance` – View/top up balance
  - `GET /api/balance` – API endpoint for balance (live updates)
  - `GET /orders` – List orders (customer view)
  - `GET /orders/<order_id>` – Order detail
- Admin/Manager
  - `GET /admin` – Admin dashboard
  - `GET /admin/orders` – Orders management
  - `POST /admin/order/<order_id>/status` – Update order status
  - `GET /admin/topup/<customer_id>` – Top up a customer balance
  - `GET /revenue` – Revenue report
  - `GET /db-explorer` – Database explorer home
  - `GET /db-explorer/table/<table_name>` – Browse a table
  - `POST /db-explorer/table/<table_name>/add` – Add row
  - `POST /db-explorer/table/<table_name>/edit` – Edit row
  - `POST /db-explorer/table/<table_name>/delete` – Delete row
  - `GET /db-explorer` – Additional explorer endpoints (tables, rows, etc.)
- Admin/Auth
  - `GET /admin` – Admin panel
  - `GET /order/<order_id>` – (If used) Order detail view for admins

For quick reference, you can consult the route handlers in `app.py` to see payloads, required fields, and responses.

---

## Database Schema (High Level)

- User_Login, User_Role (authentication & role)
- Customer, Customer_Account (profile and balance)
- Laundry_Order, Order_Item (orders and items)
- Delivery_Option, Order_Status, Item_Status
- Account_Transaction, Account_Transaction_Type
- Payment_Method, Payment
- Clothing_Status_History
- Garment_Type, Laundry_Service, Service_Category
- And additional lookup tables for statuses and categories

If you’re porting to a different database, map these entities accordingly.

---

## Running Tests

- Manual end-to-end flow: register a customer, login, add items to cart, checkout using balance, view order detail.
- Admin flows: login as admin, update order statuses, top up customers, review revenue reports.
- Database Explorer: browse, add, edit, and delete rows in test tables.

Automated tests aren’t included in this repo, but you can extend with pytest or unittest as needed.

---

## Deployment

- Ensure the SQL Server instance is running and accessible from the host where the Flask app runs.
- Ensure the ODBC driver is installed and properly configured.
- Use a production-ready WSGI server (e.g., Gunicorn) and configure environment variables accordingly.
- For production, set `FLASK_ENV=production` and disable debug mode.

---

## Environment Variables

Recommended environment variables (sample):

- `SESSION_SECRET` – Random secret for sessions
- `DB_DRIVER` – ODBC driver name (e.g., "ODBC Driver 17 for SQL Server")
- `DB_SERVER` – SQL Server host (e.g., "localhost\SQLEXPRESS")
- `DB_NAME` – Database name (e.g., "Laundry_Management")
- `DB_TRUSTED_CONNECTION` – "yes" or "no" (if using Windows auth)
- `DB_UID` / `DB_PWD` – Optional SQL Server credentials

---

## How toContribute

- Report issues and feature requests via GitHub Issues.
- Submit PRs with clear explanations and tests where possible.
- Ensure environment variables and secrets are not committed to the repository.

---

## Known Limitations

- The current implementation uses direct SQL via pyodbc without an ORM.
- The database schema must match the queries used by the app (column names/types must align).
- Frontend uses Bootstrap; ensure CDN availability or host assets locally for offline use.

---

## License

This project is licensed under the MIT License. (Replace with your actual license if different.)

---

## Acknowledgments

- Thanks to the team for the admin, revenue, and DB explorer components.
- Demo credentials in the login page:
  - Admin: admin / admin123
  - Customer: customer / customer123

---