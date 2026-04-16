import hashlib
import os
from datetime import datetime, timedelta
from decimal import Decimal
from functools import wraps

import pyodbc
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "laundry-management-dev-secret")
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=24)

DB_CONFIG = {
    "driver": os.environ.get("DB_DRIVER", "ODBC Driver 17 for SQL Server"),
    "server": os.environ.get("DB_SERVER", r"localhost\SQLEXPRESS"),
    "database": os.environ.get("DB_NAME", "Laundry_Management"),
    "trusted_connection": os.environ.get("DB_TRUSTED_CONNECTION", "yes"),
    "uid": os.environ.get("DB_UID", ""),
    "pwd": os.environ.get("DB_PWD", ""),
}


def get_db_connection():
    if DB_CONFIG["uid"] and DB_CONFIG["pwd"]:
        conn_str = (
            f"DRIVER={{{DB_CONFIG['driver']}}};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['uid']};PWD={DB_CONFIG['pwd']};"
            "TrustServerCertificate=yes;"
        )
    else:
        conn_str = (
            f"DRIVER={{{DB_CONFIG['driver']}}};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"Trusted_Connection={DB_CONFIG['trusted_connection']};"
            "TrustServerCertificate=yes;"
        )
    return pyodbc.connect(conn_str)


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def money(value):
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if session.get("role") not in ["ADMIN", "MANAGER"]:
            flash("Admin access required.", "danger")
            return redirect(url_for("index"))
        return func(*args, **kwargs)
    return wrapper


def customer_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if session.get("role") != "CUSTOMER":
            flash("Customer access required.", "danger")
            return redirect(url_for("dashboard"))
        return func(*args, **kwargs)
    return wrapper


def get_customer_balance(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT current_balance FROM Customer_Account WHERE customer_id = ?", customer_id)
    row = cursor.fetchone()
    conn.close()
    return money(row[0]) if row else 0.0


def get_cart_count():
    return sum(int(item.get("quantity", 0)) for item in session.get("cart", []))


@app.context_processor
def inject_globals():
    balance = None
    if session.get("role") == "CUSTOMER" and session.get("customer_id"):
        try:
            balance = get_customer_balance(session["customer_id"])
        except Exception:
            balance = None
    return {"cart_count": get_cart_count(), "live_balance": balance}


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ul.user_id, ul.username, ur.role_name, c.customer_id, e.employee_id
                FROM User_Login ul
                JOIN User_Role ur ON ul.role_id = ur.role_id
                LEFT JOIN Customer c ON ul.user_id = c.user_id
                LEFT JOIN Employee e ON ul.user_id = e.user_id
                WHERE ul.username = ? AND ul.password_hash = ? AND ul.is_active = 1
                """,
                username,
                hash_password(password),
            )
            user = cursor.fetchone()
            conn.close()
            if user:
                session.clear()
                session.permanent = True
                session["user_id"] = user[0]
                session["username"] = user[1]
                session["role"] = user[2]
                session["customer_id"] = user[3]
                session["employee_id"] = user[4]
                flash(f"Welcome back, {user[1]}.", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
        except Exception as exc:
            flash(f"Database connection/login error: {exc}", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        opening_balance = Decimal(request.form.get("opening_balance") or "0")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT user_id FROM User_Login WHERE username = ?", username)
            if cursor.fetchone():
                conn.close()
                flash("Username already exists.", "danger")
                return render_template("register.html")
            cursor.execute("SELECT role_id FROM User_Role WHERE role_name = 'CUSTOMER'")
            role_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO User_Login (username, password_hash, role_id)
                OUTPUT INSERTED.user_id
                VALUES (?, ?, ?)
                """,
                username,
                hash_password(password),
                role_id,
            )
            user_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO Customer (user_id, customer_name, phone, email, address)
                OUTPUT INSERTED.customer_id
                VALUES (?, ?, ?, ?, ?)
                """,
                user_id,
                name,
                phone,
                email,
                address,
            )
            customer_id = cursor.fetchone()[0]
            cursor.execute(
                "INSERT INTO Customer_Account (customer_id, current_balance) VALUES (?, ?)",
                customer_id,
                opening_balance,
            )
            if opening_balance > 0:
                cursor.execute("SELECT transaction_type_id FROM Account_Transaction_Type WHERE type_name = 'TOP_UP'")
                type_id = cursor.fetchone()[0]
                cursor.execute(
                    """
                    INSERT INTO Account_Transaction (customer_id, transaction_type_id, amount, balance_after, reference_note)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    customer_id,
                    type_id,
                    opening_balance,
                    opening_balance,
                    "Opening balance",
                )
            conn.commit()
            conn.close()
            flash("Registration successful. Please login.", "success")
            return redirect(url_for("login"))
        except Exception as exc:
            flash(f"Registration error: {exc}", "danger")
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "CUSTOMER":
        return redirect(url_for("services"))
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM Laundry_Order")
        total_orders = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM Customer")
        total_customers = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM Laundry_Service WHERE is_active = 1")
        total_services = cursor.fetchone()[0]
        cursor.execute("SELECT ISNULL(SUM(total_amount), 0) FROM Laundry_Order WHERE order_status_id NOT IN (SELECT order_status_id FROM Order_Status WHERE status_name = 'CANCELLED')")
        total_revenue = money(cursor.fetchone()[0])
        cursor.execute(
            """
            SELECT TOP 8 lo.order_id, c.customer_name, os.status_name, lo.total_amount, lo.created_at,
                   do.option_name
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Order_Status os ON lo.order_status_id = os.order_status_id
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            ORDER BY lo.created_at DESC
            """
        )
        recent_orders = cursor.fetchall()
        cursor.execute(
            """
            SELECT TOP 6 c.customer_id, c.customer_name, c.phone, ca.current_balance
            FROM Customer c
            JOIN Customer_Account ca ON c.customer_id = ca.customer_id
            ORDER BY ca.current_balance DESC
            """
        )
        customer_balances = cursor.fetchall()
        conn.close()
        return render_template(
            "dashboard.html",
            total_orders=total_orders,
            total_customers=total_customers,
            total_services=total_services,
            total_revenue=total_revenue,
            recent_orders=recent_orders,
            customer_balances=customer_balances,
        )
    except Exception as exc:
        flash(f"Dashboard error: {exc}", "danger")
        return render_template("dashboard.html", total_orders=0, total_customers=0, total_services=0, total_revenue=0, recent_orders=[], customer_balances=[])


@app.route("/services")
@login_required
def services():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT ls.service_id, ls.service_name, sc.category_name, ls.description, ls.price_per_item, ls.estimated_hours
            FROM Laundry_Service ls
            JOIN Service_Category sc ON ls.category_id = sc.category_id
            WHERE ls.is_active = 1
        """
        params = []
        if search:
            query += " AND (ls.service_name LIKE ? OR sc.category_name LIKE ? OR ls.description LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        if category:
            query += " AND sc.category_name = ?"
            params.append(category)
        query += " ORDER BY sc.category_name, ls.service_name"
        cursor.execute(query, params)
        service_rows = cursor.fetchall()
        cursor.execute("SELECT category_name FROM Service_Category ORDER BY category_name")
        categories = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT garment_type_id, garment_name FROM Garment_Type ORDER BY garment_name")
        garment_types = cursor.fetchall()
        conn.close()
        return render_template("services.html", services=service_rows, categories=categories, garment_types=garment_types, search=search, selected_category=category)
    except Exception as exc:
        flash(f"Services error: {exc}", "danger")
        return render_template("services.html", services=[], categories=[], garment_types=[], search=search, selected_category=category)


@app.route("/cart/add", methods=["POST"])
@login_required
@customer_required
def add_to_cart():
    item = {
        "service_id": int(request.form.get("service_id")),
        "garment_type_id": int(request.form.get("garment_type_id")),
        "quantity": max(1, int(request.form.get("quantity") or 1)),
        "notes": request.form.get("notes", "").strip(),
    }
    cart = session.get("cart", [])
    cart.append(item)
    session["cart"] = cart
    session.modified = True
    flash("Laundry item added to cart.", "success")
    return redirect(url_for("services"))


@app.route("/cart")
@login_required
@customer_required
def cart():
    try:
        cart_items, subtotal = build_cart_details()
        return render_template("cart.html", cart_items=cart_items, subtotal=subtotal)
    except Exception as exc:
        flash(f"Cart error: {exc}", "danger")
        return render_template("cart.html", cart_items=[], subtotal=0)


def build_cart_details():
    cart = session.get("cart", [])
    if not cart:
        return [], 0.0
    conn = get_db_connection()
    cursor = conn.cursor()
    detailed = []
    subtotal = Decimal("0")
    for index, item in enumerate(cart):
        cursor.execute(
            """
            SELECT ls.service_id, ls.service_name, ls.price_per_item, gt.garment_type_id, gt.garment_name
            FROM Laundry_Service ls
            CROSS JOIN Garment_Type gt
            WHERE ls.service_id = ? AND gt.garment_type_id = ?
            """,
            item["service_id"],
            item["garment_type_id"],
        )
        row = cursor.fetchone()
        if row:
            line_total = Decimal(str(row[2])) * int(item["quantity"])
            subtotal += line_total
            detailed.append({
                "index": index,
                "service_id": row[0],
                "service_name": row[1],
                "price_per_item": money(row[2]),
                "garment_type_id": row[3],
                "garment_name": row[4],
                "quantity": item["quantity"],
                "notes": item.get("notes", ""),
                "line_total": money(line_total),
            })
    conn.close()
    return detailed, money(subtotal)


@app.route("/cart/remove/<int:index>")
@login_required
@customer_required
def remove_cart_item(index):
    cart = session.get("cart", [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session["cart"] = cart
        session.modified = True
        flash("Item removed from cart.", "info")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
@customer_required
def checkout():
    try:
        cart_items, subtotal = build_cart_details()
        if not cart_items:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("services"))
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT delivery_option_id, option_name, price_adjustment, estimated_hours FROM Delivery_Option WHERE is_active = 1 ORDER BY price_adjustment")
        delivery_options = cursor.fetchall()
        if request.method == "POST":
            delivery_option_id = int(request.form.get("delivery_option_id"))
            pickup_address = request.form.get("pickup_address", "").strip()
            delivery_address = request.form.get("delivery_address", "").strip()
            special_instructions = request.form.get("special_instructions", "").strip()
            cursor.execute("SELECT price_adjustment FROM Delivery_Option WHERE delivery_option_id = ?", delivery_option_id)
            delivery_fee = Decimal(str(cursor.fetchone()[0]))
            total = Decimal(str(subtotal)) + delivery_fee
            balance = Decimal(str(get_customer_balance(session["customer_id"])))
            if balance < total:
                conn.close()
                flash(f"Insufficient balance. Current balance ₹{balance:.2f}, order total ₹{total:.2f}.", "danger")
                return render_template("checkout.html", cart_items=cart_items, subtotal=subtotal, delivery_options=delivery_options, balance=money(balance))
            cursor.execute("SELECT order_status_id FROM Order_Status WHERE status_name = 'PLACED'")
            placed_status_id = cursor.fetchone()[0]
            cursor.execute("SELECT item_status_id FROM Item_Status WHERE status_name = 'RECEIVED'")
            received_status_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO Laundry_Order (customer_id, delivery_option_id, order_status_id, subtotal_amount, delivery_fee, total_amount, pickup_address, delivery_address, special_instructions)
                OUTPUT INSERTED.order_id
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                session["customer_id"],
                delivery_option_id,
                placed_status_id,
                Decimal(str(subtotal)),
                delivery_fee,
                total,
                pickup_address,
                delivery_address,
                special_instructions,
            )
            order_id = cursor.fetchone()[0]
            for item in cart_items:
                cursor.execute(
                    """
                    INSERT INTO Order_Item (order_id, service_id, garment_type_id, quantity, unit_price, item_status_id, item_notes)
                    OUTPUT INSERTED.order_item_id
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    order_id,
                    item["service_id"],
                    item["garment_type_id"],
                    item["quantity"],
                    Decimal(str(item["price_per_item"])),
                    received_status_id,
                    item["notes"],
                )
                order_item_id = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO Clothing_Status_History (order_item_id, item_status_id, note) VALUES (?, ?, ?)",
                    order_item_id,
                    received_status_id,
                    "Item received at order placement",
                )
            new_balance = balance - total
            cursor.execute("UPDATE Customer_Account SET current_balance = ?, updated_at = GETDATE() WHERE customer_id = ?", new_balance, session["customer_id"])
            cursor.execute("SELECT transaction_type_id FROM Account_Transaction_Type WHERE type_name = 'ORDER_CHARGE'")
            charge_type_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO Account_Transaction (customer_id, transaction_type_id, order_id, amount, balance_after, reference_note)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                session["customer_id"],
                charge_type_id,
                order_id,
                -total,
                new_balance,
                "Laundry order payment from customer balance",
            )
            cursor.execute("SELECT payment_method_id FROM Payment_Method WHERE method_name = 'WALLET'")
            method_id = cursor.fetchone()[0]
            cursor.execute("INSERT INTO Payment (order_id, payment_method_id, amount, payment_status) VALUES (?, ?, ?, 'PAID')", order_id, method_id, total)
            conn.commit()
            conn.close()
            session["cart"] = []
            session.modified = True
            flash(f"Order #{order_id} placed successfully. Updated balance ₹{new_balance:.2f}.", "success")
            return redirect(url_for("order_detail", order_id=order_id))
        balance = get_customer_balance(session["customer_id"])
        conn.close()
        return render_template("checkout.html", cart_items=cart_items, subtotal=subtotal, delivery_options=delivery_options, balance=balance)
    except Exception as exc:
        flash(f"Checkout error: {exc}", "danger")
        return redirect(url_for("cart"))


@app.route("/balance", methods=["GET", "POST"])
@login_required
@customer_required
def balance():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if request.method == "POST":
            amount = Decimal(request.form.get("amount") or "0")
            if amount <= 0:
                flash("Top-up amount must be greater than zero.", "danger")
                return redirect(url_for("balance"))
            current = Decimal(str(get_customer_balance(session["customer_id"])))
            new_balance = current + amount
            cursor.execute("UPDATE Customer_Account SET current_balance = ?, updated_at = GETDATE() WHERE customer_id = ?", new_balance, session["customer_id"])
            cursor.execute("SELECT transaction_type_id FROM Account_Transaction_Type WHERE type_name = 'TOP_UP'")
            type_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO Account_Transaction (customer_id, transaction_type_id, amount, balance_after, reference_note)
                VALUES (?, ?, ?, ?, ?)
                """,
                session["customer_id"],
                type_id,
                amount,
                new_balance,
                "Customer balance top-up",
            )
            conn.commit()
            flash(f"Balance updated. New balance ₹{new_balance:.2f}.", "success")
        cursor.execute(
            """
            SELECT TOP 25 att.type_name, atx.amount, atx.balance_after, atx.reference_note, atx.created_at, atx.order_id
            FROM Account_Transaction atx
            JOIN Account_Transaction_Type att ON atx.transaction_type_id = att.transaction_type_id
            WHERE atx.customer_id = ?
            ORDER BY atx.created_at DESC
            """,
            session["customer_id"],
        )
        transactions = cursor.fetchall()
        current_balance = get_customer_balance(session["customer_id"])
        conn.close()
        return render_template("balance.html", balance=current_balance, transactions=transactions)
    except Exception as exc:
        flash(f"Balance error: {exc}", "danger")
        return render_template("balance.html", balance=0, transactions=[])


@app.route("/api/balance")
@login_required
@customer_required
def api_balance():
    try:
        return jsonify({"balance": get_customer_balance(session["customer_id"]), "updated_at": datetime.now().isoformat(timespec="seconds")})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/orders")
@login_required
def orders():
    status = request.args.get("status", "")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = """
            SELECT lo.order_id, c.customer_name, os.status_name, do.option_name, lo.total_amount, lo.created_at,
                   COUNT(oi.order_item_id) AS item_count
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Order_Status os ON lo.order_status_id = os.order_status_id
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            LEFT JOIN Order_Item oi ON lo.order_id = oi.order_id
            WHERE 1 = 1
        """
        params = []
        if session.get("role") == "CUSTOMER":
            query += " AND lo.customer_id = ?"
            params.append(session["customer_id"])
        if status:
            query += " AND os.status_name = ?"
            params.append(status)
        query += " GROUP BY lo.order_id, c.customer_name, os.status_name, do.option_name, lo.total_amount, lo.created_at ORDER BY lo.created_at DESC"
        cursor.execute(query, params)
        order_rows = cursor.fetchall()
        cursor.execute("SELECT status_name FROM Order_Status ORDER BY sort_order")
        statuses = [row[0] for row in cursor.fetchall()]
        conn.close()
        return render_template("orders.html", orders=order_rows, statuses=statuses, selected_status=status)
    except Exception as exc:
        flash(f"Orders error: {exc}", "danger")
        return render_template("orders.html", orders=[], statuses=[], selected_status=status)


@app.route("/orders/<int:order_id>", methods=["GET", "POST"])
@login_required
def order_detail(order_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if request.method == "POST" and session.get("role") in ["ADMIN", "MANAGER"]:
            new_status_id = int(request.form.get("order_status_id"))
            cursor.execute("UPDATE Laundry_Order SET order_status_id = ?, updated_at = GETDATE() WHERE order_id = ?", new_status_id, order_id)
            conn.commit()
            flash("Order status updated.", "success")
        query = """
            SELECT lo.order_id, c.customer_name, c.phone, c.email, os.status_name, do.option_name, do.price_adjustment,
                   lo.subtotal_amount, lo.delivery_fee, lo.total_amount, lo.pickup_address, lo.delivery_address,
                   lo.special_instructions, lo.created_at, ca.current_balance, lo.customer_id
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Customer_Account ca ON c.customer_id = ca.customer_id
            JOIN Order_Status os ON lo.order_status_id = os.order_status_id
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            WHERE lo.order_id = ?
        """
        cursor.execute(query, order_id)
        order = cursor.fetchone()
        if not order:
            conn.close()
            flash("Order not found.", "danger")
            return redirect(url_for("orders"))
        if session.get("role") == "CUSTOMER" and order[15] != session.get("customer_id"):
            conn.close()
            flash("You cannot view this order.", "danger")
            return redirect(url_for("orders"))
        cursor.execute(
            """
            SELECT oi.order_item_id, ls.service_name, gt.garment_name, oi.quantity, oi.unit_price, ist.status_name, oi.item_notes
            FROM Order_Item oi
            JOIN Laundry_Service ls ON oi.service_id = ls.service_id
            JOIN Garment_Type gt ON oi.garment_type_id = gt.garment_type_id
            JOIN Item_Status ist ON oi.item_status_id = ist.item_status_id
            WHERE oi.order_id = ?
            ORDER BY oi.order_item_id
            """,
            order_id,
        )
        items = cursor.fetchall()
        cursor.execute("SELECT order_status_id, status_name FROM Order_Status ORDER BY sort_order")
        order_statuses = cursor.fetchall()
        cursor.execute("SELECT item_status_id, status_name FROM Item_Status ORDER BY sort_order")
        item_statuses = cursor.fetchall()
        cursor.execute(
            """
            SELECT csh.order_item_id, ist.status_name, csh.note, csh.created_at
            FROM Clothing_Status_History csh
            JOIN Item_Status ist ON csh.item_status_id = ist.item_status_id
            JOIN Order_Item oi ON csh.order_item_id = oi.order_item_id
            WHERE oi.order_id = ?
            ORDER BY csh.created_at DESC
            """,
            order_id,
        )
        history = cursor.fetchall()
        conn.close()
        return render_template("order_detail.html", order=order, items=items, order_statuses=order_statuses, item_statuses=item_statuses, history=history)
    except Exception as exc:
        flash(f"Order detail error: {exc}", "danger")
        return redirect(url_for("orders"))


@app.route("/orders/<int:order_id>/items/<int:order_item_id>/status", methods=["POST"])
@login_required
@admin_required
def update_item_status(order_id, order_item_id):
    try:
        item_status_id = int(request.form.get("item_status_id"))
        note = request.form.get("note", "").strip()
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE Order_Item SET item_status_id = ? WHERE order_item_id = ? AND order_id = ?", item_status_id, order_item_id, order_id)
        cursor.execute("INSERT INTO Clothing_Status_History (order_item_id, item_status_id, note, employee_id) VALUES (?, ?, ?, ?)", order_item_id, item_status_id, note, session.get("employee_id"))
        conn.commit()
        conn.close()
        flash("Clothing item status updated.", "success")
    except Exception as exc:
        flash(f"Item status update error: {exc}", "danger")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/admin")
@login_required
@admin_required
def admin_panel():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM Customer")
        total_customers = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM Laundry_Order")
        total_orders = cursor.fetchone()[0]
        cursor.execute("SELECT ISNULL(SUM(total_amount), 0) FROM Laundry_Order")
        total_revenue = money(cursor.fetchone()[0])
        cursor.execute("SELECT ISNULL(SUM(current_balance), 0) FROM Customer_Account")
        total_balance = money(cursor.fetchone()[0])
        cursor.execute(
            """
            SELECT c.customer_id, c.customer_name, c.phone, c.email, ca.current_balance,
                   COUNT(lo.order_id) AS total_orders
            FROM Customer c
            JOIN Customer_Account ca ON c.customer_id = ca.customer_id
            LEFT JOIN Laundry_Order lo ON c.customer_id = lo.customer_id
            GROUP BY c.customer_id, c.customer_name, c.phone, c.email, ca.current_balance
            ORDER BY ca.current_balance DESC
            """
        )
        customers = cursor.fetchall()
        cursor.execute(
            """
            SELECT TOP 10 lo.order_id, c.customer_name, os.status_name, do.option_name, lo.total_amount, lo.created_at
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Order_Status os ON lo.order_status_id = os.order_status_id
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            ORDER BY lo.created_at DESC
            """
        )
        recent_orders = cursor.fetchall()
        conn.close()
        return render_template(
            "admin.html",
            total_customers=total_customers, total_orders=total_orders,
            total_revenue=total_revenue, total_balance=total_balance,
            customers=customers, recent_orders=recent_orders,
        )
    except Exception as exc:
        flash(f"Admin panel error: {exc}", "danger")
        return render_template("admin.html", total_customers=0, total_orders=0, total_revenue=0, total_balance=0, customers=[], recent_orders=[])


@app.route("/admin/orders")
@login_required
@admin_required
def orders_management():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT TOP 500 lo.order_id, c.customer_name, os.status_name, lo.order_status_id,
                   do.option_name, lo.total_amount, lo.created_at
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Order_Status os ON lo.order_status_id = os.order_status_id
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            ORDER BY lo.created_at DESC
            """
        )
        all_orders = cursor.fetchall()
        cursor.execute("SELECT order_status_id, status_name FROM Order_Status ORDER BY sort_order")
        order_statuses = cursor.fetchall()
        conn.close()
        status_counts = {}
        for o in all_orders:
            status_counts[o[2]] = status_counts.get(o[2], 0) + 1
        return render_template(
            "orders_management.html",
            all_orders=all_orders,
            order_statuses=order_statuses,
            status_counts=status_counts,
        )
    except Exception as exc:
        flash(f"Orders management error: {exc}", "danger")
        return render_template("orders_management.html", all_orders=[], order_statuses=[], status_counts={})


@app.route("/admin/order/<int:order_id>/status", methods=["POST"])
@login_required
@admin_required
def admin_update_order_status(order_id):
    try:
        new_status_id = int(request.form.get("order_status_id", 0))
        if not new_status_id:
            flash("No status selected.", "danger")
            return redirect(url_for("orders_management"))
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status_name FROM Order_Status WHERE order_status_id = ?", new_status_id
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            flash("Invalid status.", "danger")
            return redirect(url_for("orders_management"))
        status_name = row[0]
        cursor.execute(
            "UPDATE Laundry_Order SET order_status_id = ?, updated_at = GETDATE() WHERE order_id = ?",
            new_status_id, order_id,
        )
        conn.commit()
        conn.close()
        flash(f"Order #{order_id} status updated to {status_name}.", "success")
    except Exception as exc:
        flash(f"Status update error: {exc}", "danger")
    return redirect(url_for("orders_management"))


@app.route("/admin/topup/<int:customer_id>", methods=["POST"])
@login_required
@admin_required
def admin_topup(customer_id):
    amount_str = request.form.get("amount", "").strip()
    note = request.form.get("note", "").strip() or "Admin balance top-up"
    try:
        amount = Decimal(amount_str)
        if amount <= 0:
            flash("Top-up amount must be greater than zero.", "danger")
            return redirect(url_for("admin_panel"))
    except Exception:
        flash("Invalid top-up amount.", "danger")
        return redirect(url_for("admin_panel"))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT customer_name FROM Customer WHERE customer_id = ?", customer_id)
        customer_row = cursor.fetchone()
        if not customer_row:
            conn.close()
            flash("Customer not found.", "danger")
            return redirect(url_for("admin_panel"))
        customer_name = customer_row[0]

        cursor.execute(
            "SELECT current_balance FROM Customer_Account WHERE customer_id = ?",
            customer_id,
        )
        acc_row = cursor.fetchone()
        if not acc_row:
            conn.close()
            flash("Customer account not found.", "danger")
            return redirect(url_for("admin_panel"))

        current_balance = Decimal(str(acc_row[0]))
        new_balance = current_balance + amount

        cursor.execute(
            "UPDATE Customer_Account SET current_balance = ?, updated_at = GETDATE() WHERE customer_id = ?",
            new_balance,
            customer_id,
        )

        cursor.execute(
            "SELECT transaction_type_id FROM Account_Transaction_Type WHERE type_name = 'TOP_UP'",
        )
        type_row = cursor.fetchone()
        if type_row:
            cursor.execute(
                """
                INSERT INTO Account_Transaction
                    (customer_id, transaction_type_id, amount, balance_after, reference_note)
                VALUES (?, ?, ?, ?, ?)
                """,
                customer_id,
                type_row[0],
                amount,
                new_balance,
                note,
            )

        conn.commit()
        conn.close()
        flash(
            f"Added ₹{amount:.2f} to {customer_name}'s balance. New balance: ₹{new_balance:.2f}.",
            "success",
        )
    except Exception as exc:
        flash(f"Top-up error: {exc}", "danger")

    return redirect(url_for("admin_panel"))


@app.route("/revenue")
@login_required
@admin_required
def revenue_report():
    mode = request.args.get("mode", "total")
    month = request.args.get("month", datetime.now().strftime("%Y-%m"))
    year = int(request.args.get("year", datetime.now().year))
    where = "WHERE 1 = 1"
    params = []
    if mode == "monthly" and month:
        where += " AND FORMAT(lo.created_at, 'yyyy-MM') = ?"
        params.append(month)
    elif mode == "yearly" and year:
        where += " AND YEAR(lo.created_at) = ?"
        params.append(year)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"SELECT ISNULL(SUM(lo.total_amount), 0), COUNT(lo.order_id), ISNULL(AVG(lo.total_amount), 0), COUNT(DISTINCT lo.customer_id) FROM Laundry_Order lo {where}", params)
        summary = cursor.fetchone()
        cursor.execute("SELECT DISTINCT YEAR(created_at) FROM Laundry_Order ORDER BY YEAR(created_at) DESC")
        years = [row[0] for row in cursor.fetchall()] or [datetime.now().year]
        cursor.execute(
            f"""
            SELECT FORMAT(lo.created_at, 'yyyy-MM') AS period, ISNULL(SUM(lo.total_amount), 0)
            FROM Laundry_Order lo {where}
            GROUP BY FORMAT(lo.created_at, 'yyyy-MM')
            ORDER BY period
            """,
            params,
        )
        trend = cursor.fetchall()
        cursor.execute(
            f"""
            SELECT do.option_name, ISNULL(SUM(lo.delivery_fee), 0), COUNT(lo.order_id)
            FROM Laundry_Order lo
            JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
            {where}
            GROUP BY do.option_name
            ORDER BY ISNULL(SUM(lo.delivery_fee), 0) DESC
            """,
            params,
        )
        delivery = cursor.fetchall()
        cursor.execute(
            f"""
            SELECT sc.category_name, ISNULL(SUM(oi.quantity * oi.unit_price), 0)
            FROM Laundry_Order lo
            JOIN Order_Item oi ON lo.order_id = oi.order_id
            JOIN Laundry_Service ls ON oi.service_id = ls.service_id
            JOIN Service_Category sc ON ls.category_id = sc.category_id
            {where}
            GROUP BY sc.category_name
            ORDER BY ISNULL(SUM(oi.quantity * oi.unit_price), 0) DESC
            """,
            params,
        )
        category_revenue = cursor.fetchall()
        cursor.execute(
            f"""
            SELECT TOP 10 c.customer_name, COUNT(lo.order_id), ISNULL(SUM(lo.total_amount), 0), ca.current_balance
            FROM Laundry_Order lo
            JOIN Customer c ON lo.customer_id = c.customer_id
            JOIN Customer_Account ca ON c.customer_id = ca.customer_id
            {where}
            GROUP BY c.customer_name, ca.current_balance
            ORDER BY ISNULL(SUM(lo.total_amount), 0) DESC
            """,
            params,
        )
        top_customers = cursor.fetchall()
        conn.close()
        return render_template(
            "revenue.html",
            mode=mode,
            month=month,
            year=year,
            available_years=years,
            total_revenue=money(summary[0]),
            total_orders=summary[1],
            avg_order_value=money(summary[2]),
            unique_customers=summary[3],
            trend_labels=[row[0] for row in trend],
            trend_values=[money(row[1]) for row in trend],
            delivery_labels=[row[0] for row in delivery],
            delivery_values=[money(row[1]) for row in delivery],
            category_labels=[row[0] for row in category_revenue],
            category_values=[money(row[1]) for row in category_revenue],
            top_customers=top_customers,
        )
    except Exception as exc:
        flash(f"Revenue report error: {exc}", "danger")
        return render_template("revenue.html", mode=mode, month=month, year=year, available_years=[year], total_revenue=0, total_orders=0, avg_order_value=0, unique_customers=0, trend_labels=[], trend_values=[], delivery_labels=[], delivery_values=[], category_labels=[], category_values=[], top_customers=[])


@app.route("/db-explorer")
@login_required
@admin_required
def db_explorer():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_NAME")
        tables = []
        for row in cursor.fetchall():
            table = row[0]
            try:
                cursor.execute(f"SELECT COUNT(*) FROM [{table}]")
                count = cursor.fetchone()[0]
            except Exception:
                count = "N/A"
            tables.append((table, count))
        conn.close()
        return render_template("db_explorer.html", tables=tables, database=DB_CONFIG["database"])
    except Exception as exc:
        flash(f"Database explorer error: {exc}", "danger")
        return render_template("db_explorer.html", tables=[], database=DB_CONFIG["database"])


def _safe_table_name(table_name):
    """Validate table name exists in the database to prevent SQL injection."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_NAME = ?",
        table_name,
    )
    row = cursor.fetchone()
    conn.close()
    return row is not None


def _serialize_row(row, columns):
    result = {}
    for col, val in zip(columns, row):
        if isinstance(val, Decimal):
            result[col] = float(val)
        elif hasattr(val, 'isoformat'):
            result[col] = val.isoformat()
        else:
            result[col] = val
    return result


@app.route("/db-explorer/table/<table_name>")
@login_required
@admin_required
def db_explorer_table(table_name):
    if not _safe_table_name(table_name):
        return jsonify({"success": False, "error": "Table not found"}), 404
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                c.COLUMN_NAME,
                c.DATA_TYPE,
                c.IS_NULLABLE,
                COLUMNPROPERTY(OBJECT_ID(c.TABLE_SCHEMA + '.' + c.TABLE_NAME), c.COLUMN_NAME, 'IsIdentity') AS IS_IDENTITY,
                CASE WHEN kcu.COLUMN_NAME IS NOT NULL THEN 1 ELSE 0 END AS IS_PK
            FROM INFORMATION_SCHEMA.COLUMNS c
            LEFT JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
                ON tc.TABLE_NAME = c.TABLE_NAME AND tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
            LEFT JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
                ON kcu.CONSTRAINT_NAME = tc.CONSTRAINT_NAME AND kcu.COLUMN_NAME = c.COLUMN_NAME
            WHERE c.TABLE_NAME = ?
            ORDER BY c.ORDINAL_POSITION
            """,
            table_name,
        )
        col_rows = cursor.fetchall()

        columns = []
        pk_column = None
        for col_row in col_rows:
            col_info = {
                "name": col_row[0],
                "type": col_row[1],
                "is_nullable": col_row[2] == "YES",
                "is_identity": bool(col_row[3]),
                "is_pk": bool(col_row[4]),
            }
            columns.append(col_info)
            if col_info["is_pk"] and pk_column is None:
                pk_column = col_info["name"]

        cursor.execute(f"SELECT TOP 200 * FROM [{table_name}]")
        col_names = [desc[0] for desc in cursor.description]
        rows = [_serialize_row(row, col_names) for row in cursor.fetchall()]
        conn.close()

        return jsonify({"success": True, "columns": columns, "rows": rows, "pk_column": pk_column})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/db-explorer/table/<table_name>/add", methods=["POST"])
@login_required
@admin_required
def db_explorer_add_row(table_name):
    if not _safe_table_name(table_name):
        return jsonify({"success": False, "error": "Table not found"}), 404
    try:
        data = request.get_json()
        fields = {k: v for k, v in (data.get("fields") or {}).items() if v is not None and v != ""}

        if not fields:
            return jsonify({"success": False, "error": "No fields provided"}), 400

        col_list = ", ".join(f"[{col}]" for col in fields.keys())
        placeholders = ", ".join("?" for _ in fields)
        values = list(fields.values())

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"INSERT INTO [{table_name}] ({col_list}) VALUES ({placeholders})", values)
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/db-explorer/table/<table_name>/edit", methods=["POST"])
@login_required
@admin_required
def db_explorer_edit_row(table_name):
    if not _safe_table_name(table_name):
        return jsonify({"success": False, "error": "Table not found"}), 404
    try:
        data = request.get_json()
        pk_col = data.get("pk_col")
        pk_val = data.get("pk_val")
        fields = data.get("fields") or {}

        if not pk_col or pk_val is None or not fields:
            return jsonify({"success": False, "error": "Missing pk_col, pk_val or fields"}), 400

        set_clause = ", ".join(f"[{col}] = ?" for col in fields.keys())
        values = list(fields.values()) + [pk_val]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"UPDATE [{table_name}] SET {set_clause} WHERE [{pk_col}] = ?", values)
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/db-explorer/table/<table_name>/delete", methods=["POST"])
@login_required
@admin_required
def db_explorer_delete_row(table_name):
    if not _safe_table_name(table_name):
        return jsonify({"success": False, "error": "Table not found"}), 404
    try:
        data = request.get_json()
        pk_col = data.get("pk_col")
        pk_val = data.get("pk_val")

        if not pk_col or pk_val is None:
            return jsonify({"success": False, "error": "Missing pk_col or pk_val"}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM [{table_name}] WHERE [{pk_col}] = ?", pk_val)
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
