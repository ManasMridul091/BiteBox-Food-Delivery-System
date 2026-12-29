import os
import uuid
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify
from google.cloud import firestore
from google.cloud import bigquery

app = Flask(__name__)

# --------------------------------------------------
# GOOGLE CLOUD CLIENTS
# --------------------------------------------------

PROJECT_ID = os.environ.get(
    "GOOGLE_CLOUD_PROJECT",
    "ringed-furnace-502508-q8"
)

db = firestore.Client(
    project=PROJECT_ID,
    database="food-orders"
)

bq_client = bigquery.Client(project=PROJECT_ID)

BQ_DATASET = "food_delivery_analytics"
BQ_TABLE = "orders"

# --------------------------------------------------
# RESTAURANTS AND MENU
# 7 restaurants x 10 items = 70 items
# --------------------------------------------------

RESTAURANTS = [
    {
        "id": "spice-route",
        "name": "Spice Route",
        "category": "Indian Cuisine",
        "description": "Comforting Indian favourites, full of flavour.",
        "emoji": "🍛"
    },
    {
        "id": "pizza-parlour",
        "name": "Pizza Parlour",
        "category": "Pizza & Italian",
        "description": "Freshly baked pizzas and Italian classics.",
        "emoji": "🍕"
    },
    {
        "id": "burger-barn",
        "name": "Burger Barn",
        "category": "Burgers & Fast Food",
        "description": "Juicy burgers, crispy sides and more.",
        "emoji": "🍔"
    },
    {
        "id": "wok-express",
        "name": "Wok Express",
        "category": "Chinese & Asian",
        "description": "Hot woks, noodles and Asian-inspired bites.",
        "emoji": "🥡"
    },
    {
        "id": "south-spoon",
        "name": "South Spoon",
        "category": "South Indian",
        "description": "Crispy dosas, fluffy idlis and filter coffee.",
        "emoji": "🥞"
    },
    {
        "id": "biryani-house",
        "name": "Biryani House",
        "category": "Biryani & Rice",
        "description": "Aromatic rice dishes made for a hearty meal.",
        "emoji": "🍚"
    },
    {
        "id": "sweet-treats",
        "name": "Sweet Treats",
        "category": "Desserts & Drinks",
        "description": "Something sweet, chilled or refreshing.",
        "emoji": "🍰"
    }
]


def make_menu_item(
    restaurant_id,
    restaurant_name,
    item_id,
    name,
    price,
    description,
    category,
    emoji,
    vegetarian=True
):
    return {
        "id": item_id,
        "name": name,
        "price": price,
        "description": description,
        "category": category,
        "emoji": emoji,
        "vegetarian": vegetarian,
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant_name
    }


MENU = [
    # 1. SPICE ROUTE — Indian Cuisine
    make_menu_item("spice-route", "Spice Route", "paneer-butter-masala",
                   "Paneer Butter Masala", 220,
                   "Paneer in a rich, creamy tomato gravy.",
                   "Indian", "🍛"),
    make_menu_item("spice-route", "Spice Route", "dal-tadka",
                   "Dal Tadka", 160,
                   "Yellow lentils tempered with aromatic spices.",
                   "Indian", "🥣"),
    make_menu_item("spice-route", "Spice Route", "veg-thali",
                   "Veg Thali", 240,
                   "A wholesome selection of Indian favourites.",
                   "Indian", "🍱"),
    make_menu_item("spice-route", "Spice Route", "butter-naan",
                   "Butter Naan", 45,
                   "Soft naan finished with melted butter.",
                   "Indian", "🫓"),
    make_menu_item("spice-route", "Spice Route", "chole-bhature",
                   "Chole Bhature", 170,
                   "Spiced chickpeas served with fluffy bhature.",
                   "Indian", "🍽️"),
    make_menu_item("spice-route", "Spice Route", "palak-paneer",
                   "Palak Paneer", 210,
                   "Paneer cubes in a smooth spinach gravy.",
                   "Indian", "🥬"),
    make_menu_item("spice-route", "Spice Route", "veg-kolhapuri",
                   "Veg Kolhapuri", 220,
                   "Mixed vegetables in a bold Maharashtrian-style gravy.",
                   "Indian", "🌶️"),
    make_menu_item("spice-route", "Spice Route", "jeera-rice",
                   "Jeera Rice", 130,
                   "Fragrant rice tossed with cumin.",
                   "Indian", "🍚"),
    make_menu_item("spice-route", "Spice Route", "samosa",
                   "Crispy Samosa", 40,
                   "Golden pastry filled with spiced potatoes.",
                   "Indian", "🥟"),
    make_menu_item("spice-route", "Spice Route", "gulab-jamun",
                   "Gulab Jamun", 90,
                   "Soft milk-solid dumplings in sugar syrup.",
                   "Indian", "🍮"),

    # 2. PIZZA PARLOUR — Pizza & Italian
    make_menu_item("pizza-parlour", "Pizza Parlour", "margherita-pizza",
                   "Margherita Pizza", 250,
                   "Classic pizza with tomato, mozzarella and basil.",
                   "Pizza", "🍕"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "farmhouse-pizza",
                   "Farmhouse Pizza", 340,
                   "Loaded with peppers, onion, tomato and mushrooms.",
                   "Pizza", "🍕"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "corn-cheese-pizza",
                   "Corn & Cheese Pizza", 290,
                   "Sweet corn and melted cheese on a crisp base.",
                   "Pizza", "🧀"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "paneer-tikka-pizza",
                   "Paneer Tikka Pizza", 350,
                   "Spiced paneer, peppers and smoky tikka flavours.",
                   "Pizza", "🍕"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "pepperoni-pizza",
                   "Pepperoni Pizza", 390,
                   "Pepperoni slices with melted mozzarella.",
                   "Pizza", "🍕", False),
    make_menu_item("pizza-parlour", "Pizza Parlour", "white-sauce-pasta",
                   "White Sauce Pasta", 180,
                   "Creamy pasta with herbs and a cheesy sauce.",
                   "Pasta", "🍝"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "red-sauce-pasta",
                   "Red Sauce Pasta", 170,
                   "Pasta tossed in a tangy tomato sauce.",
                   "Pasta", "🍝"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "garlic-bread",
                   "Cheesy Garlic Bread", 130,
                   "Toasted garlic bread topped with cheese.",
                   "Sides", "🥖"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "lasagna",
                   "Veg Lasagna", 280,
                   "Layered pasta with vegetables and creamy sauce.",
                   "Pasta", "🍝"),
    make_menu_item("pizza-parlour", "Pizza Parlour", "chocolate-pizza",
                   "Chocolate Dessert Pizza", 220,
                   "A sweet pizza-style dessert with chocolate.",
                   "Dessert", "🍫"),

    # 3. BURGER BARN — Burgers & Fast Food
    make_menu_item("burger-barn", "Burger Barn", "classic-burger",
                   "Classic Burger", 150,
                   "A juicy patty with lettuce and house sauce.",
                   "Burger", "🍔", False),
    make_menu_item("burger-barn", "Burger Barn", "veg-burger",
                   "Crispy Veg Burger", 120,
                   "Crispy vegetable patty with fresh toppings.",
                   "Burger", "🍔"),
    make_menu_item("burger-barn", "Burger Barn", "paneer-burger",
                   "Paneer Burger", 170,
                   "Grilled paneer with creamy burger dressing.",
                   "Burger", "🍔"),
    make_menu_item("burger-barn", "Burger Barn", "double-cheese-burger",
                   "Double Cheese Burger", 220,
                   "A double-layer burger with extra cheese.",
                   "Burger", "🧀", False),
    make_menu_item("burger-barn", "Burger Barn", "crispy-chicken-burger",
                   "Crispy Chicken Burger", 190,
                   "Crunchy chicken with lettuce and mayo.",
                   "Burger", "🍔", False),
    make_menu_item("burger-barn", "Burger Barn", "french-fries",
                   "French Fries", 80,
                   "Golden, salted and crispy potato fries.",
                   "Sides", "🍟"),
    make_menu_item("burger-barn", "Burger Barn", "peri-peri-fries",
                   "Peri Peri Fries", 110,
                   "Crispy fries tossed in peri-peri seasoning.",
                   "Sides", "🍟"),
    make_menu_item("burger-barn", "Burger Barn", "onion-rings",
                   "Crispy Onion Rings", 100,
                   "Golden onion rings with a crunchy coating.",
                   "Sides", "🧅"),
    make_menu_item("burger-barn", "Burger Barn", "chicken-nuggets",
                   "Chicken Nuggets", 160,
                   "Crispy bite-sized chicken pieces.",
                   "Sides", "🍗", False),
    make_menu_item("burger-barn", "Burger Barn", "club-sandwich",
                   "Club Sandwich", 180,
                   "A toasted sandwich layered with fresh fillings.",
                   "Sandwich", "🥪"),

    # 4. WOK EXPRESS — Chinese & Asian
    make_menu_item("wok-express", "Wok Express", "veg-hakka-noodles",
                   "Veg Hakka Noodles", 160,
                   "Wok-tossed noodles with crunchy vegetables.",
                   "Noodles", "🍜"),
    make_menu_item("wok-express", "Wok Express", "schezwan-noodles",
                   "Schezwan Noodles", 180,
                   "Spicy noodles tossed in Schezwan sauce.",
                   "Noodles", "🍜"),
    make_menu_item("wok-express", "Wok Express", "veg-fried-rice",
                   "Veg Fried Rice", 150,
                   "Fried rice with vegetables and spring onion.",
                   "Rice", "🍚"),
    make_menu_item("wok-express", "Wok Express", "schezwan-fried-rice",
                   "Schezwan Fried Rice", 180,
                   "Fiery fried rice with Schezwan seasoning.",
                   "Rice", "🍚"),
    make_menu_item("wok-express", "Wok Express", "veg-manchurian",
                   "Veg Manchurian", 170,
                   "Vegetable dumplings in a savoury Indo-Chinese sauce.",
                   "Starters", "🥢"),
    make_menu_item("wok-express", "Wok Express", "chilli-paneer",
                   "Chilli Paneer", 210,
                   "Paneer tossed with peppers and chilli sauce.",
                   "Starters", "🌶️"),
    make_menu_item("wok-express", "Wok Express", "spring-rolls",
                   "Veg Spring Rolls", 130,
                   "Crispy rolls filled with seasoned vegetables.",
                   "Starters", "🥢"),
    make_menu_item("wok-express", "Wok Express", "chilli-chicken",
                   "Chilli Chicken", 240,
                   "Chicken tossed with chillies and savoury sauce.",
                   "Starters", "🍗", False),
    make_menu_item("wok-express", "Wok Express", "dimsum",
                   "Veg Dimsum", 180,
                   "Steamed dumplings with a dipping sauce.",
                   "Starters", "🥟"),
    make_menu_item("wok-express", "Wok Express", "hot-sour-soup",
                   "Hot & Sour Soup", 100,
                   "A warming soup with tangy, spicy flavours.",
                   "Soup", "🥣"),

    # 5. SOUTH SPOON — South Indian
    make_menu_item("south-spoon", "South Spoon", "plain-dosa",
                   "Plain Dosa", 90,
                   "Thin, crispy dosa served with chutney and sambar.",
                   "Dosa", "🥞"),
    make_menu_item("south-spoon", "South Spoon", "masala-dosa",
                   "Masala Dosa", 130,
                   "Crispy dosa filled with spiced potato masala.",
                   "Dosa", "🥞"),
    make_menu_item("south-spoon", "South Spoon", "mysore-masala-dosa",
                   "Mysore Masala Dosa", 160,
                   "Spiced chutney, potato filling and crispy dosa.",
                   "Dosa", "🥞"),
    make_menu_item("south-spoon", "South Spoon", "rava-dosa",
                   "Rava Dosa", 140,
                   "A lacy, crisp dosa made with semolina batter.",
                   "Dosa", "🥞"),
    make_menu_item("south-spoon", "South Spoon", "idli-sambar",
                   "Idli Sambar", 80,
                   "Soft steamed idlis served with sambar.",
                   "Breakfast", "🍘"),
    make_menu_item("south-spoon", "South Spoon", "medu-vada",
                   "Medu Vada", 90,
                   "Crispy lentil doughnuts with coconut chutney.",
                   "Breakfast", "🍩"),
    make_menu_item("south-spoon", "South Spoon", "uttapam",
                   "Vegetable Uttapam", 120,
                   "A savoury rice pancake topped with vegetables.",
                   "Breakfast", "🥞"),
    make_menu_item("south-spoon", "South Spoon", "lemon-rice",
                   "Lemon Rice", 120,
                   "Rice flavoured with lemon, curry leaves and spices.",
                   "Rice", "🍋"),
    make_menu_item("south-spoon", "South Spoon", "curd-rice",
                   "Curd Rice", 110,
                   "Cooling rice mixed with seasoned yoghurt.",
                   "Rice", "🍚"),
    make_menu_item("south-spoon", "South Spoon", "filter-coffee",
                   "South Indian Filter Coffee", 60,
                   "Aromatic filter coffee with milk.",
                   "Drinks", "☕"),

    # 6. BIRYANI HOUSE — Biryani & Rice
    make_menu_item("biryani-house", "Biryani House", "veg-biryani",
                   "Veg Biryani", 180,
                   "Fragrant basmati rice with vegetables and spices.",
                   "Biryani", "🍚"),
    make_menu_item("biryani-house", "Biryani House", "paneer-biryani",
                   "Paneer Biryani", 220,
                   "Basmati rice layered with spiced paneer.",
                   "Biryani", "🍚"),
    make_menu_item("biryani-house", "Biryani House", "chicken-biryani",
                   "Chicken Biryani", 220,
                   "Aromatic rice with spiced chicken.",
                   "Biryani", "🍗", False),
    make_menu_item("biryani-house", "Biryani House", "hyderabadi-biryani",
                   "Hyderabadi Chicken Biryani", 280,
                   "Layered dum biryani with bold spices.",
                   "Biryani", "🍗", False),
    make_menu_item("biryani-house", "Biryani House", "egg-biryani",
                   "Egg Biryani", 190,
                   "Fragrant biryani served with boiled eggs.",
                   "Biryani", "🥚", False),
    make_menu_item("biryani-house", "Biryani House", "mutton-biryani",
                   "Mutton Biryani", 340,
                   "Slow-cooked mutton with fragrant basmati rice.",
                   "Biryani", "🍖", False),
    make_menu_item("biryani-house", "Biryani House", "jeera-pulao",
                   "Jeera Pulao", 130,
                   "Fluffy rice tempered with cumin.",
                   "Rice", "🍚"),
    make_menu_item("biryani-house", "Biryani House", "kashmiri-pulao",
                   "Kashmiri Pulao", 200,
                   "Mildly sweet rice with fruits and nuts.",
                   "Rice", "🍇"),
    make_menu_item("biryani-house", "Biryani House", "raita",
                   "Boondi Raita", 60,
                   "Cooling yoghurt with crunchy boondi.",
                   "Sides", "🥣"),
    make_menu_item("biryani-house", "Biryani House", "chicken-kebab",
                   "Chicken Kebab", 240,
                   "Spiced chicken kebabs grilled until tender.",
                   "Starters", "🍢", False),

    # 7. SWEET TREATS — Desserts & Drinks
    make_menu_item("sweet-treats", "Sweet Treats", "chocolate-brownie",
                   "Chocolate Brownie", 120,
                   "Rich chocolate brownie with a fudgy centre.",
                   "Dessert", "🍫"),
    make_menu_item("sweet-treats", "Sweet Treats", "cheesecake",
                   "Classic Cheesecake", 190,
                   "Creamy cheesecake with a buttery base.",
                   "Dessert", "🍰"),
    make_menu_item("sweet-treats", "Sweet Treats", "chocolate-lava-cake",
                   "Chocolate Lava Cake", 150,
                   "Warm chocolate cake with a molten centre.",
                   "Dessert", "🍫"),
    make_menu_item("sweet-treats", "Sweet Treats", "ice-cream",
                   "Vanilla Ice Cream", 90,
                   "Classic vanilla ice cream.",
                   "Dessert", "🍨"),
    make_menu_item("sweet-treats", "Sweet Treats", "gulab-jamun-dessert",
                   "Gulab Jamun", 90,
                   "Traditional milk dumplings in sweet syrup.",
                   "Dessert", "🍮"),
    make_menu_item("sweet-treats", "Sweet Treats", "chocolate-milkshake",
                   "Chocolate Milkshake", 140,
                   "A thick, chilled chocolate shake.",
                   "Drinks", "🥤"),
    make_menu_item("sweet-treats", "Sweet Treats", "mango-shake",
                   "Mango Shake", 130,
                   "A refreshing mango milkshake.",
                   "Drinks", "🥭"),
    make_menu_item("sweet-treats", "Sweet Treats", "fresh-lime-soda",
                   "Fresh Lime Soda", 70,
                   "Refreshing lime soda, sweet or salted.",
                   "Drinks", "🍋"),
    make_menu_item("sweet-treats", "Sweet Treats", "cold-coffee",
                   "Cold Coffee", 120,
                   "Chilled coffee blended with milk.",
                   "Drinks", "🧋"),
    make_menu_item("sweet-treats", "Sweet Treats", "coke",
                   "Coke", 50,
                   "A chilled fizzy soft drink.",
                   "Drinks", "🥤")
]

# --------------------------------------------------
# BACKEND VALIDATION HELPERS
# --------------------------------------------------

MAX_CUSTOMER_NAME_LENGTH = 80
MAX_ITEM_QUANTITY = 20


ORDER_STATUS_TRANSITIONS = {
    "PLACED": {
        "CONFIRMED", "PREPARING", "OUT_FOR_DELIVERY",
        "DELIVERED", "CANCELLED"
    },
    "CONFIRMED": {
        "PLACED", "PREPARING", "OUT_FOR_DELIVERY",
        "DELIVERED", "CANCELLED"
    },
    "PREPARING": {
        "CONFIRMED", "OUT_FOR_DELIVERY", "DELIVERED",
        "CANCELLED"
    },
    "OUT_FOR_DELIVERY": {
        "PREPARING", "DELIVERED", "CANCELLED"
    },
    "DELIVERED": set(),
    "CANCELLED": set(),
}



def validate_customer_name(value):
    """Validate and normalize a customer-provided name."""
    if not isinstance(value, str):
        return None, "Customer name must be text."

    name = value.strip()

    if len(name) < 2:
        return None, "Please enter a name with at least 2 characters."

    if len(name) > MAX_CUSTOMER_NAME_LENGTH:
        return None, "Customer name cannot exceed 80 characters."

    if any(ord(char) < 32 or ord(char) == 127 for char in name):
        return None, "Customer name contains invalid characters."

    return name, None


def validate_order_items(selected_items):
    """Validate client cart data and calculate prices from the server menu."""
    if not isinstance(selected_items, list) or not selected_items:
        return None, None, "Please select at least one item."

    if len(selected_items) > len(MENU):
        return None, None, "Too many different items in the order."

    menu_by_id = {item["id"]: item for item in MENU}
    quantities = {}

    for selected in selected_items:
        if not isinstance(selected, dict):
            return None, None, "An item in your cart is invalid."

        item_id = selected.get("id")
        if not isinstance(item_id, str) or item_id not in menu_by_id:
            return None, None, "Your cart contains an unknown menu item."

        raw_quantity = selected.get("quantity", 1)

        # Reject booleans, fractional values, and other unexpected types.
        if isinstance(raw_quantity, bool):
            return None, None, "Item quantities must be whole numbers."
        if isinstance(raw_quantity, int):
            quantity = raw_quantity
        elif isinstance(raw_quantity, str) and raw_quantity.isdigit():
            quantity = int(raw_quantity)
        else:
            return None, None, "Item quantities must be whole numbers."

        if quantity < 1 or quantity > MAX_ITEM_QUANTITY:
            return None, None, "Each item quantity must be between 1 and 20."

        quantities[item_id] = quantities.get(item_id, 0) + quantity
        if quantities[item_id] > MAX_ITEM_QUANTITY:
            return None, None, "The quantity of a single item cannot exceed 20."

    order_items = []
    total_amount = 0

    for item_id, quantity in quantities.items():
        menu_item = menu_by_id[item_id]
        item_total = menu_item["price"] * quantity

        order_items.append({
            "id": menu_item["id"],
            "name": menu_item["name"],
            "restaurant_id": menu_item["restaurant_id"],
            "restaurant_name": menu_item["restaurant_name"],
            "quantity": quantity,
            "price": menu_item["price"],
            "item_total": item_total,
        })
        total_amount += item_total

    return order_items, total_amount, None


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template(
        "index.html",
        menu=MENU,
        restaurants=RESTAURANTS
    )


# --------------------------------------------------
# TRACK ORDER PAGE
# --------------------------------------------------

@app.route("/track")
def track_page():
    return render_template("track.html")


# --------------------------------------------------
# ADMIN PAGE
# --------------------------------------------------

@app.route("/admin")
def admin_page():
    return render_template("admin.html")


# --------------------------------------------------
# PLACE ORDER
# --------------------------------------------------

@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Please submit a valid order.",
        }), 400

    customer_name, name_error = validate_customer_name(
        data.get("customer_name")
    )
    if name_error:
        return jsonify({"success": False, "error": name_error}), 400

    order_items, total_amount, items_error = validate_order_items(
        data.get("items")
    )
    if items_error:
        return jsonify({"success": False, "error": items_error}), 400

    order_id = "ORD-" + uuid.uuid4().hex[:8].upper()
    order_time = datetime.now(timezone.utc)

    order_data = {
        "order_id": order_id,
        "customer_name": customer_name,
        "food_items": order_items,
        "total_amount": total_amount,
        "status": "PLACED",
        "order_time": order_time,
        "estimated_delivery_minutes": 40,
        "delivery_time": None,
    }

    # Firestore is the primary order store. create() prevents overwriting
    # an existing document if an order ID collision ever occurs.
    try:
        db.collection("orders").document(order_id).create(order_data)
    except Exception:
        app.logger.exception("Failed to save order %s to Firestore", order_id)
        return jsonify({
            "success": False,
            "error": "We couldn't place your order. Please try again.",
        }), 500

    # BigQuery is an analytics store. A temporary analytics failure must not
    # invalidate an order already saved successfully in Firestore.
    try:
        insert_bigquery_record(order_data)
    except Exception:
        app.logger.exception(
            "Order %s was saved to Firestore, but BigQuery sync failed",
            order_id,
        )

    return jsonify({
        "success": True,
        "order_id": order_id,
        "total_amount": total_amount,
        "status": "PLACED",
    }), 201

# --------------------------------------------------
# GET SINGLE ORDER
# --------------------------------------------------

@app.route("/api/orders/<order_id>")
def get_order(order_id):
    document = (
        db.collection("orders")
        .document(order_id)
        .get()
    )

    if not document.exists:
        return jsonify({"error": "Order not found"}), 404

    data = document.to_dict()

    if data.get("order_time"):
        data["order_time"] = data["order_time"].isoformat()

    if data.get("delivery_time"):
        data["delivery_time"] = data["delivery_time"].isoformat()

    return jsonify(data)


# --------------------------------------------------
# GET ALL ORDERS
# --------------------------------------------------

@app.route("/api/orders")
def get_orders():
    orders = []

    documents = (
        db.collection("orders")
        .order_by(
            "order_time",
            direction=firestore.Query.DESCENDING
        )
        .stream()
    )

    for document in documents:
        data = document.to_dict()

        if data.get("order_time"):
            data["order_time"] = data["order_time"].isoformat()

        if data.get("delivery_time"):
            data["delivery_time"] = data["delivery_time"].isoformat()

        orders.append(data)

    return jsonify(orders)


# --------------------------------------------------
# UPDATE ORDER STATUS
# --------------------------------------------------

@app.route("/api/orders/<order_id>/status", methods=["PUT"])
def update_status(order_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Please submit a valid status.",
        }), 400

    new_status = data.get("status")
    if not isinstance(new_status, str):
        return jsonify({"success": False, "error": "Invalid status."}), 400

    new_status = new_status.strip().upper()
    if new_status not in ORDER_STATUS_TRANSITIONS:
        return jsonify({"success": False, "error": "Invalid status."}), 400

    order_ref = db.collection("orders").document(order_id)

    try:
        transaction = db.transaction()

        @firestore.transactional
        def update_order_transaction(transaction):
            snapshot = order_ref.get(transaction=transaction)
            if not snapshot.exists:
                return "NOT_FOUND"

            order = snapshot.to_dict()
            current_status = order.get("status")

            if new_status == current_status:
                return "UNCHANGED"

            allowed_next = ORDER_STATUS_TRANSITIONS.get(current_status, set())
            if new_status not in allowed_next:
                return "INVALID_TRANSITION"

            update_data = {"status": new_status}
            if new_status == "DELIVERED":
                update_data["delivery_time"] = datetime.now(timezone.utc)

            transaction.update(order_ref, update_data)
            return "UPDATED"

        result = update_order_transaction(transaction)
    except Exception:
        app.logger.exception("Failed to update order %s", order_id)
        return jsonify({
            "success": False,
            "error": "Unable to update the order status right now.",
        }), 500

    if result == "NOT_FOUND":
        return jsonify({"success": False, "error": "Order not found."}), 404

    if result == "INVALID_TRANSITION":
        return jsonify({
            "success": False,
            "error": "This status transition is not allowed.",
        }), 409

    if result == "UNCHANGED":
        return jsonify({
            "success": True,
            "order_id": order_id,
            "status": new_status,
            "message": "Order already has this status.",
        }), 200

    try:
        update_bigquery_status(order_id, new_status)
    except Exception:
        app.logger.exception(
            "Order %s was updated in Firestore, but BigQuery sync failed",
            order_id,
        )

    return jsonify({
        "success": True,
        "order_id": order_id,
        "status": new_status,
    }), 200

# --------------------------------------------------
# BIGQUERY INSERT
# --------------------------------------------------

def insert_bigquery_record(order):
    table_id = f"{PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}"

    row = {
        "order_id": order["order_id"],
        "customer_name": order["customer_name"],
        "total_amount": order["total_amount"],
        "status": order["status"],
        "order_time": order["order_time"].isoformat(),
        "delivery_time": None,
        "estimated_delivery_minutes": order["estimated_delivery_minutes"],
    }

    errors = bq_client.insert_rows_json(table_id, [row])
    if errors:
        raise RuntimeError(
            f"BigQuery insert failed for {order['order_id']}: {errors}"
        )

# --------------------------------------------------
# BIGQUERY STATUS UPDATE
# --------------------------------------------------

def update_bigquery_status(order_id, new_status):
    query = f"""
    UPDATE `{PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}`
    SET status = @status
    WHERE order_id = @order_id
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("status", "STRING", new_status),
            bigquery.ScalarQueryParameter("order_id", "STRING", order_id)
        ]
    )

    query_job = bq_client.query(query, job_config=job_config)
    query_job.result()


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "food-delivery-system",
        "menu_items": len(MENU),
        "restaurants": len(RESTAURANTS)
    })


# --------------------------------------------------
# RUN
# --------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
