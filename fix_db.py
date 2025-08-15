import sqlite3

def add_missing_columns():
    conn = sqlite3.connect('pos.db')
    cursor = conn.cursor()

    sales_columns = {
        'total_amount': 'REAL',
        'payment_type': 'TEXT',
        'paid_amount': 'REAL',
        'timestamp': 'TEXT'
    }

    sales_items_columns = {
        'price': 'REAL'
    }

    for column, data_type in sales_columns.items():
        try:
            cursor.execute(f"ALTER TABLE sales ADD COLUMN {column} {data_type}")
            print(f"✅ Added column '{column}' to 'sales'")
        except sqlite3.OperationalError as e:
            if f'duplicate column name: {column}' in str(e) or 'already exists' in str(e):
                print(f"ℹ️ Column '{column}' already exists in 'sales'")
            else:
                print(f"❌ Error adding column '{column}' to 'sales': {e}")

    for column, data_type in sales_items_columns.items():
        try:
            cursor.execute(f"ALTER TABLE sales_items ADD COLUMN {column} {data_type}")
            print(f"✅ Added column '{column}' to 'sales_items'")
        except sqlite3.OperationalError as e:
            if f'duplicate column name: {column}' in str(e) or 'already exists' in str(e):
                print(f"ℹ️ Column '{column}' already exists in 'sales_items'")
            else:
                print(f"❌ Error adding column '{column}' to 'sales_items': {e}")

    conn.commit()
    conn.close()
    print("🎉 Database schema updated successfully.")

if __name__ == "__main__":
    add_missing_columns()
