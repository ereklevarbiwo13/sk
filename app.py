import os
from datetime import datetime

from flask import Flask, render_template, redirect, url_for, flash, request, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, FloatField
from wtforms.validators import DataRequired, Length, Regexp, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = "skema-school-project-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///schema.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(300), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)
    specs = db.Column(db.Text, nullable=False)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(300), nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    items = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class RegisterForm(FlaskForm):
    username = StringField("მომხმარებლის სახელი", validators=[DataRequired(), Length(min=3, max=20)])
    password = PasswordField("პაროლი", validators=[DataRequired(), Length(min=6, max=50)])
    phone = StringField(
        "ტელეფონი",
        validators=[
            DataRequired(),
            Length(min=9, max=15),
            Regexp(r"^\+?[0-9\s-]{9,15}$", message="ტელეფონი უნდა იყოს სწორი ფორმატის"),
        ],
    )
    address = TextAreaField("გადასაცემელი მისამართი", validators=[DataRequired(), Length(min=10, max=200)])
    submit = SubmitField("რეგისტრაცია")

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("ეს მომხმარებლის სახელი უკვე გამოყენებულია.")


class LoginForm(FlaskForm):
    username = StringField("მომხმარებლის სახელი", validators=[DataRequired(), Length(min=3, max=20)])
    password = PasswordField("პაროლი", validators=[DataRequired()])
    submit = SubmitField("შესვლა")


class CheckoutForm(FlaskForm):
    phone = StringField(
        "ტელეფონი",
        validators=[
            DataRequired(),
            Length(min=9, max=15),
            Regexp(r"^\+?[0-9\s-]{9,15}$", message="ტელეფონი უნდა იყოს სწორი ფორმატის"),
        ],
    )
    address = TextAreaField("მიწოდების მისამართი", validators=[DataRequired(), Length(min=10, max=200)])
    payment_method = SelectField(
        "გადახდის მეთოდი",
        choices=[("Cash on Delivery", "ნაღდი ანგარიშსწორება"), ("Card Payment", "ბარათით გადახდა")],
        validators=[DataRequired()],
    )
    submit = SubmitField("შეკვეთის დადასტურება")


class AdminProductForm(FlaskForm):
    name = StringField("პროდუქტის სახელი", validators=[DataRequired(), Length(min=3, max=120)])
    price = FloatField("ფასი", validators=[DataRequired()])
    specs = TextAreaField("სპეციფიკაციები", validators=[DataRequired(), Length(min=5, max=300)])
    submit = SubmitField("პროდუქტის დამატება")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    total_items = sum(cart.values()) if cart else 0
    return {"cart_item_count": total_items}


def seed_products():
    if Product.query.count() > 0:
        return

    products = [
        ("Arduino Uno R3", 27.0, "ATmega328P, 5V, 14 Digital I/O, 6 Analog, 16MHz"),
        ("Arduino Nano", 18.0, "ATmega328P, 5V, USB Mini, კომპაქტური ზომა"),
        ("Arduino Mega 2560", 65.0, "ATmega2560, 54 Digital I/O, 16 Analog, 16MHz"),
        ("ESP32 DevKit", 32.0, "Wi-Fi, Bluetooth, Dual-Core, 240MHz"),
        ("ESP8266 NodeMCU", 22.0, "Wi-Fi, USB, 80MHz, Lua/Arduino მხარდაჭერა"),
        ("Breadboard 830", 12.0, "830 კონტაქტი, უსადუღებო მონტაჟი"),
        ("Breadboard Power Module", 10.0, "3.3V/5V, MB102"),
        ("Jumper Wire (120 ც.)", 12.0, "Male-Male, Male-Female, Female-Female"),
        ("SG90 Servo Motor", 12.0, "180°, 4.8–6V, 1.8kg/cm"),
        ("MG996R Servo", 28.0, "Metal Gear, 10kg/cm, 4.8–7.2V"),
        ("DC Gear Motor TT", 8.0, "3–6V, პლასტმასის რედუქტორი"),
        ("Stepper Motor 28BYJ-48", 15.0, "5V, 64:1 გადაცემა"),
        ("ULN2003 Driver", 8.0, "Stepper Motor Driver"),
        ("L298N Motor Driver", 18.0, "Dual H-Bridge, 2A, 5–35V"),
        ("HC-SR04 Ultrasonic", 10.0, "2–400 სმ, 5V"),
        ("DHT11", 9.0, "ტემპერატურა და ტენიანობა"),
        ("PIR Motion Sensor", 10.0, "5–20V, მოძრაობის დეტექცია"),
        ("Flame Sensor", 8.0, "ცეცხლის აღმოჩენა"),
        ("Rain Sensor", 10.0, "წვიმის დეტექტორი"),
        ("Soil Moisture Sensor", 9.0, "ნადაგის ტენიანობის გაზომვა"),
        ("RFID RC522", 15.0, "13.56MHz, SPI"),
        ("Bluetooth HC-05", 20.0, "Bluetooth 2.0, Serial UART"),
        ("Relay Module 1 Channel", 10.0, "5V, 10A"),
        ("LCD 1602 I2C", 18.0, "16×2 სიმბოლო, I2C"),
        ("OLED Display 0.96\"", 22.0, "128×64, I2C, OLED"),
        ("Joystick Module", 8.0, "X/Y ღერძები, ღილაკი"),
        ("Sound Sensor", 8.0, "მიკროფონის მოდული"),
        ("Buzzer Module", 5.0, "3.3V–5V, აქტიური"),
        ("Push Button", 1.0, "4 პინი, 12×12 მმ"),
        ("Potentiometer 10K", 3.0, "10kΩ, 3 პინი"),
    ]

    for name, price, specs in products:
        db.session.add(Product(name=name, price=price, specs=specs))
    db.session.commit()


def seed_admin_user():
    if User.query.filter_by(username="admin").first():
        return
    admin = User(
        username="admin",
        password_hash=generate_password_hash("admin123"),
        phone="+995555000000",
        address="თბილისი, TBC Education",
        is_admin=True,
    )
    db.session.add(admin)
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_products()
    seed_admin_user()


@app.route("/")
def index():
    query = request.args.get("search", "").strip()
    if query:
        products = Product.query.filter(Product.name.ilike(f"%{query}%")) .all()
    else:
        products = Product.query.order_by(Product.id).all()
    return render_template("index.html", products=products, query=query)


@app.route("/add-to-cart", methods=["POST"])
def add_to_cart():
    product_id = request.form.get("product_id")
    product = Product.query.get_or_404(int(product_id))
    cart = session.get("cart", {})
    cart[str(product.id)] = cart.get(str(product.id), 0) + 1
    session["cart"] = cart
    flash(f"{product.name} დაემატა კალათაში.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    cart_items = []
    total = 0.0
    for product_id, qty in cart_data.items():
        product = Product.query.get(int(product_id))
        if product:
            cart_items.append({"product": product, "qty": qty})
            total += product.price * qty

    form = CheckoutForm()
    if current_user.is_authenticated:
        form.phone.data = current_user.phone
        form.address.data = current_user.address

    return render_template("cart.html", cart_items=cart_items, total=round(total, 2), form=form)


@app.route("/cart/remove/<int:product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    flash("პროდუქტი ამოღებულია კალათიდან.", "info")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
def checkout():
    form = CheckoutForm()
    cart_data = session.get("cart", {})
    cart_items = []
    total = 0.0
    for product_id, qty in cart_data.items():
        product = Product.query.get(int(product_id))
        if product:
            cart_items.append({"product": product, "qty": qty})
            total += product.price * qty

    if not cart_items:
        flash("კალათა ცარიელია.", "warning")
        return redirect(url_for("cart"))

    if form.validate_on_submit():
        username = current_user.username if current_user.is_authenticated else "guest"
        items_summary = "\n".join([f"{item['product'].name} x{item['qty']}" for item in cart_items])
        order = Order(
            username=username,
            phone=form.phone.data,
            address=form.address.data,
            payment_method=form.payment_method.data,
            total_price=round(total, 2),
            items=items_summary,
        )
        db.session.add(order)
        db.session.commit()
        session["cart"] = {}
        flash("შეკვეთა წარმატებით მიღებულია!", "success")
        return redirect(url_for("index"))

    flash("ფორმა არ არის სწორად შევსებული.", "danger")
    return render_template("cart.html", cart_items=cart_items, total=round(total, 2), form=form)


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            password_hash=generate_password_hash(form.password.data),
            phone=form.phone.data,
            address=form.address.data,
            is_admin=False,
        )
        db.session.add(user)
        db.session.commit()
        flash("რეგისტრაცია წარმატებით დასრულდა!", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash("შესვლა წარმატებით განხორციელდა.", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("index"))
        flash("არასწორი მომხმარებლის სახელი ან პაროლი.", "danger")
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("წარმატებით გამოხვალეთ.", "info")
    return redirect(url_for("index"))


@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if not current_user.is_admin:
        abort(403)

    form = AdminProductForm()
    if form.validate_on_submit():
        product = Product(name=form.name.data.strip(), price=form.price.data, specs=form.specs.data.strip())
        db.session.add(product)
        db.session.commit()
        flash("ახალი კომპონენტი დაემატა.", "success")
        return redirect(url_for("admin"))

    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin.html", form=form, orders=orders)


if __name__ == "__main__":
    app.run(debug=True)
