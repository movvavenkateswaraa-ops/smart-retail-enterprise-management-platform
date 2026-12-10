"""Smart Retail Enterprise Management Platform. Run: streamlit run app.py"""

import sqlite3

import streamlit as st

import database as db

st.set_page_config(page_title="Smart Retail", layout="wide")
db.init()
st.title("Smart Retail Enterprise Management Platform")

# Show the message saved before the last page refresh
if "message" in st.session_state:
    st.success(st.session_state.pop("message"))


def done(message):
    st.session_state.message = message
    st.rerun()


page = st.sidebar.radio("Menu", ["Dashboard", "Billing", "Inventory", "Suppliers"])
products = db.query("SELECT * FROM products ORDER BY name")
names = dict(zip(products.id, products.name))

if page == "Dashboard":
    sales = db.query(
        "SELECT s.sale_date, p.name AS product, s.quantity, s.total "
        "FROM sales s JOIN products p ON p.id = s.product_id ORDER BY s.id DESC")
    low = products[products.stock <= products.reorder_level]
    c1, c2, c3 = st.columns(3)
    c1.metric("Total revenue", f"${sales.total.sum():,.2f}")
    c2.metric("Items sold", int(sales.quantity.sum()))
    c3.metric("Low stock products", len(low))
    if len(low):
        st.warning("Smart alert: reorder these products")
        st.dataframe(low[["name", "stock", "reorder_level"]], hide_index=True)
    if len(sales):
        st.subheader("Revenue by product")
        st.bar_chart(sales.groupby("product").total.sum())
        st.subheader("Sales history")
        st.dataframe(sales, hide_index=True)
    else:
        st.info("No sales yet. Make a sale on the Billing page.")

elif page == "Billing":
    product_id = st.selectbox("Product", list(names), format_func=names.get)
    row = products.set_index("id").loc[product_id]
    st.write(f"Price: ${row.price:.2f} | In stock: {int(row.stock)}")
    quantity = st.number_input("Quantity", min_value=1, step=1)
    if st.button("Generate bill"):
        try:
            total = db.sell(int(product_id), int(quantity))
        except ValueError as error:
            st.error(str(error))
        else:
            done(f"Sold {quantity} x {names[product_id]}. Total: ${total:.2f}")

elif page == "Inventory":
    st.dataframe(db.query(
        "SELECT p.name, p.price, p.stock, p.reorder_level, s.name AS supplier "
        "FROM products p JOIN suppliers s ON s.id = p.supplier_id ORDER BY p.name"),
        hide_index=True)

    st.subheader("Restock")
    product_id = st.selectbox("Product", list(names), format_func=names.get)
    quantity = st.number_input("Quantity to add", min_value=1, step=1)
    if st.button("Add stock"):
        db.restock(int(product_id), int(quantity))
        done("Stock updated")

    st.subheader("Add new product")
    suppliers = db.query("SELECT * FROM suppliers")
    supplier_names = dict(zip(suppliers.id, suppliers.name))
    with st.form("product"):
        name = st.text_input("Name").strip()
        price = st.number_input("Price", min_value=0.01)
        stock = st.number_input("Opening stock", min_value=0, step=1)
        level = st.number_input("Reorder level", min_value=0, step=1, value=10)
        supplier_id = st.selectbox("Supplier", list(supplier_names),
                                   format_func=supplier_names.get)
        if st.form_submit_button("Add product"):
            if not name:
                st.error("Enter a product name")
            else:
                try:
                    db.add_product(name, price, int(stock), int(level), int(supplier_id))
                except sqlite3.IntegrityError:
                    st.error("This product already exists")
                else:
                    done("Product added")

else:
    st.dataframe(db.query("SELECT name, phone FROM suppliers ORDER BY name"),
                 hide_index=True)
    with st.form("supplier"):
        name = st.text_input("Supplier name").strip()
        phone = st.text_input("Phone")
        if st.form_submit_button("Add supplier"):
            if not name:
                st.error("Enter a supplier name")
            else:
                try:
                    db.add_supplier(name, phone)
                except sqlite3.IntegrityError:
                    st.error("This supplier already exists")
                else:
                    done("Supplier added")
