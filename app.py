
import streamlit as st
import pandas as pd
from database import create_tables, get_connection

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Thrift Shop Manager",
    page_icon="👗",
    layout="wide"
)

create_tables()
conn = get_connection()

# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================

def get_data(query, params=()):
    return pd.read_sql_query(query, conn, params=params)


def money(amount):
    return f"KSh {amount:,.2f}"


def get_profit_data():
    sales = get_data("""
        SELECT quantity, total_amount, buying_price
        FROM sales
    """)

    expenses = get_data("""
        SELECT amount FROM expenses
    """)

    revenue = sales["total_amount"].sum() if not sales.empty else 0

    cogs = (
        (sales["quantity"] * sales["buying_price"]).sum()
        if not sales.empty else 0
    )

    gross_profit = revenue - cogs

    total_expenses = (
        expenses["amount"].sum()
        if not expenses.empty else 0
    )

    net_profit = gross_profit - total_expenses

    return revenue, cogs, gross_profit, total_expenses, net_profit


def get_product_options(products):
    return {
        f"{row['name']} (ID: {row['id']})": int(row["id"])
        for _, row in products.iterrows()
    }


def get_sales_history():
    return get_data("""
        SELECT
            sales.id,
            products.name AS product,
            sales.quantity,
            sales.buying_price,
            sales.total_amount,
            sales.sale_date
        FROM sales
        LEFT JOIN products
            ON sales.product_id = products.id
        ORDER BY sales.id DESC
    """)


# ==========================================
# 3. APPLICATION HEADER AND NAVIGATION
# ==========================================

st.title("👗 Thrift Shop Manager")
st.caption("Your complete thrift business management system")

st.sidebar.title("👗 Thrift Shop Manager")
st.sidebar.caption("Business Management System")

threshold = st.sidebar.number_input(
    "Low-stock alert level",
    min_value=1,
    max_value=100,
    value=3,
    step=1
)

menu = st.sidebar.selectbox(
    "Navigation",
    [
        "Dashboard",
        "Inventory",
        "Sales",
        "Expenses",
        "Reports"
    ]
)

categories = [
    "Dresses",
    "Tops",
    "Trousers",
    "Skirts",
    "Jackets",
    "Shoes",
    "Accessories",
    "Other"
]


# ==========================================
# 4. DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.header("📊 Business Dashboard")

    products = get_data("""
        SELECT * FROM products
        WHERE is_archived = 0
        ORDER BY id DESC
    """)

    sales = get_data("SELECT * FROM sales")
    expenses = get_data("SELECT * FROM expenses")

    total_products = len(products)

    total_stock = (
        products["quantity"].sum()
        if not products.empty else 0
    )

    (
        revenue,
        cogs,
        gross_profit,
        total_expenses,
        net_profit
    ) = get_profit_data()

    archived_count = get_data("""
        SELECT COUNT(*) AS total
        FROM products
        WHERE is_archived = 1
    """).iloc[0]["total"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Active Products", total_products)
    col2.metric("Available Stock", int(total_stock))
    col3.metric("Total Revenue", money(revenue))
    col4.metric("Total Expenses", money(total_expenses))

    st.divider()

    st.subheader("💰 Business Profitability")

    col1, col2, col3 = st.columns(3)

    col1.metric("Cost of Goods Sold", money(cogs))
    col2.metric("Gross Profit", money(gross_profit))
    col3.metric("Net Profit", money(net_profit))

    if net_profit > 0:
        st.success("Your business is currently making a net profit.")

    elif net_profit < 0:
        st.warning("Your business is currently operating at a net loss.")

    else:
        st.info("Your business has broken even.")

    st.caption(
        "Net profit is calculated after deducting the buying cost "
        "of products sold and other recorded business expenses."
    )

    st.metric("Archived Products", int(archived_count))

    st.divider()

    if not sales.empty:
        st.subheader("📈 Sales Overview")
        st.bar_chart(sales["total_amount"])

    st.subheader("Recent Products")

    if not products.empty:
        st.dataframe(
            products.head(5),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No active products available yet.")

    st.divider()

    st.subheader("⚠️ Stock Alerts")

    if not products.empty:

        low_stock = products[
            (products["quantity"] > 0) &
            (products["quantity"] <= threshold)
        ]

        out_of_stock = products[
            products["quantity"] == 0
        ]

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Low Stock Products**")

            if not low_stock.empty:
                st.warning("Some products need restocking.")

                st.dataframe(
                    low_stock[["name", "category", "quantity"]],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success("No low-stock products.")

        with col2:
            st.write("**Out of Stock Products**")

            if not out_of_stock.empty:
                st.error("Some products are out of stock.")

                st.dataframe(
                    out_of_stock[["name", "category", "quantity"]],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success("No products are out of stock.")

    else:
        st.info("Add products to monitor your stock.")


# ==========================================
# 5. INVENTORY MANAGEMENT
# ==========================================

elif menu == "Inventory":

    st.header("📦 Inventory Management")

    # --------------------------------------
    # ADD NEW PRODUCT
    # --------------------------------------

    st.subheader("➕ Add New Product")

    with st.form("add_product_form"):

        name = st.text_input("Product Name")

        category = st.selectbox(
            "Category",
            categories
        )

        col1, col2 = st.columns(2)

        buying_price = col1.number_input(
            "Buying Price (KSh)",
            min_value=0.0,
            step=50.0
        )

        selling_price = col2.number_input(
            "Selling Price (KSh)",
            min_value=0.0,
            step=50.0
        )

        quantity = st.number_input(
            "Quantity",
            min_value=0,
            step=1
        )

        add_button = st.form_submit_button("Add Product")

        if add_button:

            if not name.strip():
                st.error("Enter a product name.")

            elif selling_price <= buying_price:
                st.error(
                    "Selling price must be greater than buying price."
                )

            elif quantity <= 0:
                st.error("Quantity must be at least 1.")

            else:

                conn.execute("""
                    INSERT INTO products
                    (name, category, buying_price, selling_price, quantity)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    name.strip(),
                    category,
                    buying_price,
                    selling_price,
                    int(quantity)
                ))

                conn.commit()

                st.success("Product added successfully!")
                st.rerun()

    st.divider()

    # --------------------------------------
    # ACTIVE INVENTORY
    # --------------------------------------

    st.subheader("Available Products")

    products = get_data("""
        SELECT * FROM products
        WHERE is_archived = 0
        ORDER BY id DESC
    """)

    if not products.empty:

        st.dataframe(
            products.drop(columns=["is_archived"]),
            use_container_width=True,
            hide_index=True
        )

        product_options = get_product_options(products)

        st.divider()

        # ----------------------------------
        # EDIT PRODUCT
        # ----------------------------------

        st.subheader("✏️ Edit Product")

        selected_product = st.selectbox(
            "Select product to edit",
            list(product_options.keys()),
            key="edit_product"
        )

        product_id = product_options[selected_product]

        product = products[
            products["id"] == product_id
        ].iloc[0]

        current_category = str(product["category"])

        with st.form("edit_product_form"):

            edit_name = st.text_input(
                "Product Name",
                value=str(product["name"])
            )

            edit_category = st.selectbox(
                "Category",
                categories,
                index=(
                    categories.index(current_category)
                    if current_category in categories else 0
                )
            )

            col1, col2 = st.columns(2)

            edit_buying_price = col1.number_input(
                "Buying Price (KSh)",
                min_value=0.0,
                value=float(product["buying_price"]),
                step=50.0
            )

            edit_selling_price = col2.number_input(
                "Selling Price (KSh)",
                min_value=0.0,
                value=float(product["selling_price"]),
                step=50.0
            )

            edit_quantity = st.number_input(
                "Quantity",
                min_value=0,
                value=int(product["quantity"]),
                step=1
            )

            update_button = st.form_submit_button("Update Product")

            if update_button:

                if not edit_name.strip():
                    st.error("Product name cannot be empty.")

                elif edit_selling_price <= edit_buying_price:
                    st.error(
                        "Selling price must be greater than buying price."
                    )

                else:

                    conn.execute("""
                        UPDATE products
                        SET name = ?,
                            category = ?,
                            buying_price = ?,
                            selling_price = ?,
                            quantity = ?
                        WHERE id = ? AND is_archived = 0
                    """, (
                        edit_name.strip(),
                        edit_category,
                        edit_buying_price,
                        edit_selling_price,
                        int(edit_quantity),
                        product_id
                    ))

                    conn.commit()

                    st.success("Product updated successfully!")
                    st.rerun()

        st.divider()

        # ----------------------------------
        # RESTOCK PRODUCT
        # ----------------------------------

        st.subheader("📦 Restock Product")

        restock_product = st.selectbox(
            "Select product to restock",
            list(product_options.keys()),
            key="restock_product"
        )

        restock_id = product_options[restock_product]

        restock_quantity = st.number_input(
            "Additional Quantity",
            min_value=1,
            step=1,
            key="restock_quantity"
        )

        if st.button("Restock Product"):

            conn.execute("""
                UPDATE products
                SET quantity = quantity + ?
                WHERE id = ? AND is_archived = 0
            """, (int(restock_quantity), restock_id))

            conn.commit()

            st.success("Product restocked successfully!")
            st.rerun()

        st.divider()

        # ----------------------------------
        # ARCHIVE PRODUCT
        # ----------------------------------

        st.subheader("📁 Archive Product")

        st.info(
            "Archiving removes a product from active inventory "
            "without deleting its previous sales records."
        )

        archive_product = st.selectbox(
            "Select product to archive",
            list(product_options.keys()),
            key="archive_product"
        )

        archive_id = product_options[archive_product]

        confirm_archive = st.checkbox(
            "I confirm that I want to archive this product.",
            key="confirm_archive"
        )

        if st.button("Archive Product"):

            if not confirm_archive:
                st.warning("Please confirm before archiving.")

            else:

                conn.execute("""
                    UPDATE products
                    SET is_archived = 1
                    WHERE id = ?
                """, (archive_id,))

                conn.commit()

                st.success(
                    "Product archived. Its sales history has been preserved."
                )

                st.rerun()

        st.divider()

        # ----------------------------------
        # DELETE PRODUCT
        # ----------------------------------

        st.subheader("🗑️ Permanently Delete Product")

        st.warning(
            "Permanent deletion is only allowed for products "
            "that have no recorded sales."
        )

        delete_product = st.selectbox(
            "Select product to delete",
            list(product_options.keys()),
            key="delete_product"
        )

        delete_id = product_options[delete_product]

        confirm_delete = st.checkbox(
            "I understand this action cannot be undone.",
            key="confirm_delete"
        )

        if st.button("Delete Product"):

            if not confirm_delete:
                st.warning("Please confirm before deleting.")

            else:

                sales_count = conn.execute("""
                    SELECT COUNT(*)
                    FROM sales
                    WHERE product_id = ?
                """, (delete_id,)).fetchone()[0]

                if sales_count > 0:

                    st.error(
                        "This product has recorded sales. "
                        "Archive it instead to preserve sales history."
                    )

                else:

                    conn.execute("""
                        DELETE FROM products
                        WHERE id = ?
                    """, (delete_id,))

                    conn.commit()

                    st.success("Product permanently deleted.")
                    st.rerun()

    else:
        st.info("No active products available. Add your first product.")

    st.divider()

    # --------------------------------------
    # ARCHIVED PRODUCTS
    # --------------------------------------

    st.subheader("📁 Archived Products")

    archived_products = get_data("""
        SELECT * FROM products
        WHERE is_archived = 1
        ORDER BY id DESC
    """)

    if not archived_products.empty:

        st.dataframe(
            archived_products.drop(columns=["is_archived"]),
            use_container_width=True,
            hide_index=True
        )

        archived_options = get_product_options(archived_products)

        restore_product = st.selectbox(
            "Select product to restore",
            list(archived_options.keys()),
            key="restore_product"
        )

        restore_id = archived_options[restore_product]

        if st.button("Restore Product"):

            conn.execute("""
                UPDATE products
                SET is_archived = 0
                WHERE id = ?
            """, (restore_id,))

            conn.commit()

            st.success("Product restored to active inventory!")
            st.rerun()

    else:
        st.info("There are no archived products.")


# ==========================================
# 6. SALES MANAGEMENT
# ==========================================

elif menu == "Sales":

    st.header("💰 Sales Management")

    st.subheader("Record a New Sale")

    products = get_data("""
        SELECT * FROM products
        WHERE quantity > 0 AND is_archived = 0
        ORDER BY name
    """)

    if not products.empty:

        product_options = get_product_options(products)

        selected_product = st.selectbox(
            "Select Product",
            list(product_options.keys())
        )

        product_id = product_options[selected_product]

        product = products[
            products["id"] == product_id
        ].iloc[0]

        st.write(
            f"Selling Price: {money(product['selling_price'])}"
        )

        sale_quantity = st.number_input(
            "Quantity Sold",
            min_value=1,
            max_value=int(product["quantity"]),
            step=1
        )

        total_amount = sale_quantity * product["selling_price"]

        st.write(f"Total Amount: {money(total_amount)}")

        if st.button("Record Sale"):

            try:

                conn.execute("BEGIN IMMEDIATE")

                update_result = conn.execute("""
                    UPDATE products
                    SET quantity = quantity - ?
                    WHERE id = ?
                      AND quantity >= ?
                      AND is_archived = 0
                """, (
                    int(sale_quantity),
                    product_id,
                    int(sale_quantity)
                ))

                if update_result.rowcount != 1:
                    conn.rollback()
                    st.error(
                        "Sale could not be completed. "
                        "Please check the available stock."
                    )

                else:

                    conn.execute("""
                        INSERT INTO sales
                        (product_id, quantity, total_amount, buying_price)
                        VALUES (?, ?, ?, ?)
                    """, (
                        product_id,
                        int(sale_quantity),
                        float(total_amount),
                        float(product["buying_price"])
                    ))

                    conn.commit()

                    st.success("Sale recorded successfully!")
                    st.rerun()

            except Exception as error:
                conn.rollback()
                st.error(f"Unable to record sale: {error}")

    else:
        st.warning("No active products are available for sale.")

    st.divider()

    # --------------------------------------
    # SALES HISTORY
    # --------------------------------------

    st.subheader("📋 Sales History")

    sales = get_sales_history()

    if not sales.empty:

        sales["sale_date"] = pd.to_datetime(
            sales["sale_date"],
            errors="coerce"
        )

        search = st.text_input(
            "🔍 Search sales by product name"
        )

        filtered_sales = sales.copy()

        if search:
            filtered_sales = filtered_sales[
                filtered_sales["product"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

        st.dataframe(
            filtered_sales,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # ----------------------------------
        # DAILY SALES SUMMARY
        # ----------------------------------

        st.subheader("📅 Daily Sales Summary")

        valid_sales = sales.dropna(
            subset=["sale_date"]
        ).copy()

        if not valid_sales.empty:

            valid_sales["Date"] = (
                valid_sales["sale_date"].dt.strftime("%Y-%m-%d")
            )

            daily_sales = (
                valid_sales.groupby("Date")["total_amount"]
                .sum()
                .reset_index()
            )

            daily_sales.columns = [
                "Date",
                "Total Revenue (KSh)"
            ]

            st.dataframe(
                daily_sales.sort_values(
                    "Date",
                    ascending=False
                ),
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Daily Revenue Chart")

            chart_data = daily_sales.set_index("Date")

            st.bar_chart(
                chart_data["Total Revenue (KSh)"]
            )

            st.metric(
                "Total Sales Revenue",
                money(valid_sales["total_amount"].sum())
            )

        else:
            st.info("No valid transaction dates available.")

        st.divider()

        st.subheader("Download Sales History")

        st.download_button(
            "Download Sales Report",
            data=sales.to_csv(index=False),
            file_name="sales_history.csv",
            mime="text/csv"
        )

    else:
        st.info("No sales transactions recorded yet.")


# ==========================================
# 7. EXPENSE MANAGEMENT
# ==========================================

elif menu == "Expenses":

    st.header("💸 Expense Management")

    st.subheader("Record a Business Expense")

    with st.form("expense_form"):

        description = st.text_input("Expense Description")

        amount = st.number_input(
            "Amount (KSh)",
            min_value=0.0,
            step=50.0
        )

        submit_expense = st.form_submit_button("Record Expense")

        if submit_expense:

            if not description.strip():
                st.error("Enter an expense description.")

            elif amount <= 0:
                st.error("Enter a valid expense amount.")

            else:

                conn.execute("""
                    INSERT INTO expenses (description, amount)
                    VALUES (?, ?)
                """, (description.strip(), amount))

                conn.commit()

                st.success("Expense recorded successfully!")
                st.rerun()

    st.divider()

    st.subheader("Expense History")

    expenses = get_data("""
        SELECT * FROM expenses
        ORDER BY id DESC
    """)

    if not expenses.empty:

        st.dataframe(
            expenses,
            use_container_width=True,
            hide_index=True
        )

        total_expenses = expenses["amount"].sum()

        st.metric(
            "Total Business Expenses",
            money(total_expenses)
        )

        st.download_button(
            "Download Expense Report",
            data=expenses.to_csv(index=False),
            file_name="expenses_report.csv",
            mime="text/csv"
        )

    else:
        st.info("No business expenses recorded yet.")


# ==========================================
# 8. BUSINESS REPORTS
# ==========================================

elif menu == "Reports":

    st.header("📈 Business Reports")

    (
        revenue,
        cogs,
        gross_profit,
        total_expenses,
        net_profit
    ) = get_profit_data()

    st.subheader("💰 Financial Performance")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Sales Revenue", money(revenue))
    col2.metric("Cost of Goods Sold", money(cogs))
    col3.metric("Gross Profit", money(gross_profit))

    col1, col2 = st.columns(2)

    col1.metric("Total Business Expenses", money(total_expenses))
    col2.metric("Net Profit", money(net_profit))

    st.divider()

    # --------------------------------------
    # PROFIT BREAKDOWN
    # --------------------------------------

    st.subheader("Profit Calculation Breakdown")

    profit_breakdown = pd.DataFrame({
        "Description": [
            "Sales Revenue",
            "Cost of Goods Sold",
            "Gross Profit",
            "Other Business Expenses",
            "Net Profit"
        ],
        "Amount (KSh)": [
            revenue,
            -cogs,
            gross_profit,
            -total_expenses,
            net_profit
        ]
    })

    st.dataframe(
        profit_breakdown,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Gross Profit = Sales Revenue - Cost of Goods Sold. "
        "Net Profit = Gross Profit - Other Business Expenses."
    )

    if net_profit > 0:
        st.success(
            f"Your business has made a net profit of {money(net_profit)}."
        )

    elif net_profit < 0:
        st.warning(
            f"Your business has recorded a net loss of {money(abs(net_profit))}."
        )

    else:
        st.info("Your business has broken even.")

    st.divider()

    # --------------------------------------
    # SALES REPORT
    # --------------------------------------

    st.subheader("Sales Report")

    sales = get_sales_history()

    if not sales.empty:
        st.dataframe(
            sales,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No sales records available.")

    # --------------------------------------
    # EXPENSE REPORT
    # --------------------------------------

    st.subheader("Expense Report")

    expenses = get_data("""
        SELECT * FROM expenses
        ORDER BY id DESC
    """)

    if not expenses.empty:
        st.dataframe(
            expenses,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No expense records available.")

    # --------------------------------------
    # ACTIVE INVENTORY REPORT
    # --------------------------------------

    st.subheader("Active Inventory Report")

    products = get_data("""
        SELECT * FROM products
        WHERE is_archived = 0
        ORDER BY id DESC
    """)

    if not products.empty:
        st.dataframe(
            products.drop(columns=["is_archived"]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No active inventory records available.")

    # --------------------------------------
    # ARCHIVED INVENTORY REPORT
    # --------------------------------------

    st.subheader("Archived Inventory Report")

    archived_products = get_data("""
        SELECT * FROM products
        WHERE is_archived = 1
        ORDER BY id DESC
    """)

    if not archived_products.empty:
        st.dataframe(
            archived_products.drop(columns=["is_archived"]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No archived inventory records available.")

    st.divider()

    # --------------------------------------
    # DOWNLOAD REPORTS
    # --------------------------------------

    st.subheader("Download Business Reports")

    col1, col2, col3 = st.columns(3)

    col1.download_button(
        "Download Inventory",
        products.drop(columns=["is_archived"]).to_csv(index=False),
        file_name="inventory_report.csv",
        mime="text/csv"
    )

    col2.download_button(
        "Download Sales",
        sales.to_csv(index=False),
        file_name="sales_report.csv",
        mime="text/csv"
    )

    col3.download_button(
        "Download Expenses",
        expenses.to_csv(index=False),
        file_name="expenses_report.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Financial Profit Report",
        profit_breakdown.to_csv(index=False),
        file_name="profit_report.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Archived Products",
        archived_products.drop(columns=["is_archived"]).to_csv(index=False),
        file_name="archived_products.csv",
        mime="text/csv"
    )


# ==========================================
# 9. CLOSE DATABASE CONNECTION
# ==========================================

conn.close()
