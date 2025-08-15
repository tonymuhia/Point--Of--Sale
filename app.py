# Full updated `app.py`
# This version includes all bug fixes and correct field references for sales and sales_items.
# It also ensures image upload, POS sale completion, and total_amount/payment_type fields are working correctly.

from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('pos'))

        flash('Invalid username or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    return render_template('admin_dashboard.html')

@app.route('/admin/pos', methods=['GET', 'POST'])
def pos():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()

    if request.method == 'POST':
        payment_type = request.form['payment_type']
        paid_amount_str = request.form.get('paid_amount', '').strip()

        if not paid_amount_str:
            flash('Please enter the amount paid.', 'danger')
            conn.close()
            return redirect(url_for('pos'))

        try:
            paid_amount = float(paid_amount_str)
        except ValueError:
            flash('Invalid amount paid. Please enter a valid number.', 'danger')
            conn.close()
            return redirect(url_for('pos'))

        user_id = session['user_id']
        product_ids = request.form.getlist('product[]')
        quantities = request.form.getlist('quantity[]')

        items = []
        total = 0

        for pid, qty in zip(product_ids, quantities):
            if not pid or not qty.strip():
                continue
            try:
                quantity = int(qty)
            except ValueError:
                continue  # skip invalid quantity
            if quantity <= 0:
                continue

            product = conn.execute('SELECT * FROM products WHERE id = ?', (pid,)).fetchone()
            if product:
                price = product['price']
                total += price * quantity
                items.append((int(pid), quantity, price))

        if not items:
            flash('No valid products selected.', 'danger')
            conn.close()
            return redirect(url_for('pos'))

        # Insert into sales table
        conn.execute(
            'INSERT INTO sales (user_id, total_amount, payment_type, paid_amount, timestamp) VALUES (?, ?, ?, ?, ?)',
            (user_id, total, payment_type, paid_amount, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        )
        sale_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]

        # Insert sale items and update stock
        for product_id, quantity, price in items:
            conn.execute(
                'INSERT INTO sales_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)',
                (sale_id, product_id, quantity, price)
            )
            conn.execute(
                'UPDATE products SET stock = stock - ? WHERE id = ?',
                (quantity, product_id)
            )

        conn.commit()
        conn.close()

        change = max(0, paid_amount - total)
        flash(f'Sale completed successfully! Change: KES {change:.2f}', 'success')
        return redirect(url_for('pos'))

    conn.close()
    return render_template('pos.html', products=products)

@app.route('/admin/products', methods=['GET', 'POST'])
def products():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()

    if request.method == 'POST':
        name = request.form['name']
        description = request.form.get('description', '')
        price = float(request.form['price'])
        stock = int(request.form['stock'])

        image_file = request.files.get('image')
        filename = ''
        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image_file.save(filepath)

        conn.execute('INSERT INTO products (name, description, price, stock, image) VALUES (?, ?, ?, ?, ?)',
                     (name, description, price, stock, filename))
        conn.commit()

    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/admin/users')
def manage_users():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users WHERE role = "cashier"').fetchall()
    conn.close()
    return render_template('user_management.html', users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

    flash('User deleted successfully!', 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/users/create', methods=['POST'])
def create_user():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    first_name = request.form['first_name']
    last_name = request.form['last_name']
    phone = request.form['phone']
    username = request.form['username']
    password = request.form['password']

    conn = get_db_connection()
    conn.execute('INSERT INTO users (first_name, last_name, phone, username, password, role) VALUES (?, ?, ?, ?, ?, ?)',
                 (first_name, last_name, phone, username, password, 'cashier'))
    conn.commit()
    conn.close()

    flash('User created successfully!', 'success')
    return redirect(url_for('manage_users'))

@app.route('/admin/inventory')
def inventory():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return render_template('inventory.html', products=products)

@app.route('/admin/make_purchase', methods=['POST'])
def make_purchase():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    product_id = request.form['product_id']
    quantity = int(request.form['quantity'])

    conn = get_db_connection()
    conn.execute('UPDATE products SET stock = stock + ? WHERE id = ?', (quantity, product_id))
    conn.execute('INSERT INTO purchases (product_id, quantity, purchase_date) VALUES (?, ?, ?)',
                 (product_id, quantity, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

    flash('Stock added successfully!', 'success')
    return redirect(url_for('inventory'))

@app.route('/admin/update_stock/<int:product_id>', methods=['POST'])
def update_stock(product_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    new_stock = int(request.form['new_stock'])

    conn = get_db_connection()
    conn.execute('UPDATE products SET stock = ? WHERE id = ?', (new_stock, product_id))
    conn.commit()
    conn.close()

    flash('Stock updated successfully!', 'success')
    return redirect(url_for('inventory'))

@app.route('/admin/sales', methods=['GET', 'POST'])
def view_sales():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # Get filters
    cashier_filter = request.args.get('cashier')
    date_from = request.args.get('from')
    date_to = request.args.get('to')

    query = '''
        SELECT sales.*, users.username,
        (SELECT SUM(quantity) FROM sales_items WHERE sales_items.sale_id = sales.id) as items_sold
        FROM sales
        LEFT JOIN users ON users.id = sales.user_id
        WHERE 1 = 1
    '''
    params = []

    if cashier_filter:
        query += ' AND users.username = ?'
        params.append(cashier_filter)

    if date_from:
        query += ' AND date(timestamp) >= date(?)'
        params.append(date_from)

    if date_to:
        query += ' AND date(timestamp) <= date(?)'
        params.append(date_to)

    query += ' ORDER BY timestamp DESC'

    c.execute(query, params)
    sales = c.fetchall()

    # Get list of cashiers for dropdown
    c.execute("SELECT username FROM users WHERE role = 'user'")
    cashiers = c.fetchall()

    # Calculate total revenue
    total_sales = sum(sale['total_amount'] for sale in sales)

    conn.close()

    return render_template('sales.html', sales=sales, cashiers=cashiers,
                           selected_cashier=cashier_filter, date_from=date_from,
                           date_to=date_to, total_sales=total_sales)

@app.route('/admin/sales/delete/<int:sale_id>', methods=['POST'])
def delete_sale(sale_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    conn.execute('DELETE FROM sales_items WHERE sale_id = ?', (sale_id,))
    conn.execute('DELETE FROM sales WHERE id = ?', (sale_id,))
    conn.commit()
    conn.close()

    flash('Sale deleted successfully.', 'success')
    return redirect(url_for('view_sales'))

@app.route('/admin/reports', methods=['GET', 'POST'])
def reports():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')

    conn = get_db_connection()

    if start_date and end_date:
        sales = conn.execute("SELECT * FROM sales WHERE DATE(timestamp) BETWEEN ? AND ?", (start_date, end_date)).fetchall()
    else:
        sales = conn.execute("SELECT * FROM sales").fetchall()

    total_revenue = sum(sale['total_amount'] for sale in sales)
    total_sales = len(sales)

    user_sales = conn.execute('''
        SELECT users.username, COUNT(sales.id) AS sale_count, SUM(sales.total_amount) AS total_sales
        FROM sales
        JOIN users ON sales.user_id = users.id
        GROUP BY users.username
    ''').fetchall()

    top_products = conn.execute('''
        SELECT products.name, SUM(sales_items.quantity) as total_quantity
        FROM sales_items
        JOIN products ON sales_items.product_id = products.id
        GROUP BY sales_items.product_id
        ORDER BY total_quantity DESC
        LIMIT 5
    ''').fetchall()

    conn.close()

    return render_template('reports.html',
                           sales=sales,
                           total_revenue=total_revenue,
                           total_sales=total_sales,
                           user_sales=user_sales,
                           top_products=top_products,
                           start_date=start_date,
                           end_date=end_date)

if __name__ == '__main__':
    app.run(debug=True)
