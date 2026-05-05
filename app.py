from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

# DATABASE
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///store.db'
db = SQLAlchemy(app)

# IMAGE UPLOAD
UPLOAD_FOLDER = 'static/images'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# =======================
# MODELS
# =======================

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    price = db.Column(db.Integer)
    image = db.Column(db.String(100))
    category = db.Column(db.String(50))

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100))
    address = db.Column(db.String(200))
    total = db.Column(db.Integer)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer)
    product_name = db.Column(db.String(100))
    price = db.Column(db.Integer)
    quantity = db.Column(db.Integer)

# CREATE DATABASE
with app.app_context():
    db.create_all()

# =======================
# HOME
# =======================
@app.route("/")
def home():
    search = request.args.get("search", "")
    category = request.args.get("category", "")

    query = Product.query

    if search:
        query = query.filter(Product.name.contains(search))

    if category:
        query = query.filter_by(category=category)

    return render_template("index.html", products=query.all())

# =======================
# PRODUCT PAGE
# =======================
@app.route("/product/<int:id>")
def product_detail(id):
    product = Product.query.get_or_404(id)
    return render_template("product.html", product=product)

# =======================
# CART
# =======================
@app.route("/add_to_cart/<int:id>")
def add_to_cart(id):
    cart = session.get("cart", {})
    cart[str(id)] = cart.get(str(id), 0) + 1
    session["cart"] = cart
    return redirect("/cart")

@app.route("/increase/<int:id>")
def increase(id):
    cart = session.get("cart", {})
    cart[str(id)] += 1
    session["cart"] = cart
    return redirect("/cart")

@app.route("/decrease/<int:id>")
def decrease(id):
    cart = session.get("cart", {})
    cart[str(id)] -= 1
    if cart[str(id)] <= 0:
        del cart[str(id)]
    session["cart"] = cart
    return redirect("/cart")

@app.route("/remove/<int:id>")
def remove(id):
    cart = session.get("cart", {})
    cart.pop(str(id), None)
    session["cart"] = cart
    return redirect("/cart")

@app.route("/cart")
def cart():
    cart = session.get("cart", {})
    items = []
    total = 0

    for id, qty in cart.items():
        product = Product.query.get(int(id))
        if product:
            item_total = product.price * qty
            total += item_total
            items.append({
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "qty": qty,
                "total": item_total
            })

    return render_template("cart.html", cart_items=items, total=total)

# =======================
# CHECKOUT
# =======================
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = session.get("cart", {})
    total = 0
    items = []

    for id, qty in cart.items():
        product = Product.query.get(int(id))
        if product:
            total += product.price * qty
            items.append((product, qty))

    if request.method == "POST":
        order = Order(
            customer_name=request.form["name"],
            address=request.form["address"],
            total=total
        )
        db.session.add(order)
        db.session.commit()

        # SAVE ORDER ITEMS
        for product, qty in items:
            order_item = OrderItem(
                order_id=order.id,
                product_name=product.name,
                price=product.price,
                quantity=qty
            )
            db.session.add(order_item)

        db.session.commit()

        session["cart"] = {}
        return redirect("/orders")

    return render_template("checkout.html", total=total)

# =======================
# ADMIN LOGIN
# =======================
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "1234":
            session["admin"] = True
            return redirect("/dashboard")
    return render_template("admin.html")

# =======================
# DASHBOARD
# =======================
@app.route("/dashboard")
def dashboard():
    if not session.get("admin"):
        return redirect("/admin")

    products = Product.query.all()
    return render_template("dashboard.html", products=products)

# =======================
# VIEW ORDERS (FULL DETAILS)
# =======================
@app.route("/orders")
def orders():
    if not session.get("admin"):
        return redirect("/admin")

    orders = Order.query.all()
    order_data = []

    for order in orders:
        items = OrderItem.query.filter_by(order_id=order.id).all()

        order_data.append({
            "order": order,
            "items": items
        })

    return render_template("orders.html", order_data=order_data)

# =======================
# ADD PRODUCT (UPLOAD)
# =======================
@app.route("/add_product", methods=["POST"])
def add_product():
    if not session.get("admin"):
        return redirect("/admin")

    file = request.files["image"]

    if file and file.filename != "":
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    else:
        filename = ""

    new_product = Product(
        name=request.form["name"],
        price=int(request.form["price"]),
        image=filename,
        category=request.form["category"]
    )

    db.session.add(new_product)
    db.session.commit()

    return redirect("/dashboard")

# =======================
# DELETE PRODUCT
# =======================
@app.route("/delete/<int:id>")
def delete(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return redirect("/dashboard")

# =======================
# RUN
# =======================
if __name__ == "__main__":
    app.run(debug=True)