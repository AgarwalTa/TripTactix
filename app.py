import os
from dotenv import load_dotenv
from openai import OpenAI
import uuid
import time
import random
import stripe

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

load_dotenv()

client = OpenAI()

import sqlite3
import io
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session,
    send_file, abort
)

from werkzeug.security import generate_password_hash, check_password_hash

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


# =========================
# APP SETUP
# =========================
app = Flask(__name__)
app.secret_key = "dev_secret_key"

# =========================
# ADMIN CREDENTIALS
# =========================
ADMIN_EMAIL = "admin@TripTactix.com"
ADMIN_PASSWORD = "admin12345"

import re

def is_valid_email(email):
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email)

def is_valid_password(password):
    return 10 <= len(password) <= 16 and " " not in password


import random

OFFLINE_KNOWLEDGE = {
    "budget": [
        "TripTactix helps you plan trips based on your budget preferences, such as low, medium, or high ranges. This ensures you see destinations that realistically fit your spending plan. You can always adjust your budget before confirming the booking.",
        "Budget planning in TripTactix is designed to be flexible and user-friendly. Once you select a budget range, the app recommends destinations that align with it, helping you avoid unexpected costs."
    ],
    "booking": [
        "You can book a trip by choosing a destination, selecting the number of days, and confirming your budget. After reviewing the details, you’ll be guided to a secure payment step. Once payment is completed, your booking is instantly confirmed.",
        "Booking a trip on TripTactix is a simple step-by-step process. You select your preferences, confirm the details, and complete payment to finalize your trip."
    ],
    "payment": [
        "Payments in TripTactix are simulated to demonstrate a secure booking workflow. Once the payment is successful, your ticket and receipt are generated immediately. This allows you to experience a real-world booking flow without external dependencies.",
        "TripTactix uses a secure payment simulation for demonstration purposes. After payment, you can download your ticket and receipt from the confirmation screen."
    ],
    "ticket": [
        "After your booking is confirmed, you can download your travel ticket instantly. The ticket contains your booking ID, destination, duration, and payment details. It serves as your official proof of booking.",
        "Your ticket becomes available immediately after payment confirmation. You can download it anytime from the confirmation page or your dashboard."
    ],
    "receipt": [
        "A payment receipt is generated once your transaction is completed successfully. This receipt includes the amount paid, payment method, and booking reference. You can download it for your records at any time.",
        "Receipts in TripTactix are automatically created after payment confirmation. They help ensure transparency and can be used for future reference."
    ],
    "default": [
        "I can help you with trip bookings, budgets, payments, tickets, and travel planning. Try asking about any of these topics, and I’ll guide you through the process.",
        "I’m here to assist you with planning and managing your trips on TripTactix. You can ask about destinations, payments, or booking steps anytime."
    ]
}


def detect_intent(message):
    message = message.lower()

    if any(word in message for word in ["budget", "cost", "price"]):
        return "budget"
    if any(word in message for word in ["book", "booking", "reserve"]):
        return "booking"
    if any(word in message for word in ["pay", "payment", "card"]):
        return "payment"
    if any(word in message for word in ["ticket"]):
        return "ticket"
    if any(word in message for word in ["receipt", "invoice"]):
        return "receipt"

    return "default"



# =========================
# DATA
# =========================
DESTINATIONS = [

    # ======================
    # 🌴 BEACH (Relax)
    # ======================

    # Low Budget (≤10k)
    {"name": "Gokarna", "country": "India", "type": "beach", "budget": 8000, "image": "gokarna.png"},
    {"name": "Varkala", "country": "India", "type": "beach", "budget": 9000, "image": "varkala.png"},

    # Mid Budget
    {"name": "Goa", "country": "India", "type": "beach", "budget": 15000, "image": "goa.png"},

    # High / Premium
    {"name": "Bali", "country": "Indonesia", "type": "beach", "budget": 45000, "image": "bali.png"},
    {"name": "Maldives", "country": "Maldives", "type": "beach", "budget": 90000, "image": "maldives.png"},
    {"name": "Shimla", "country": "India", "type": "mountain", "budget": 10000, "image": "manali.png"},
{"name": "Queenstown", "country": "New Zealand", "type": "mountain", "budget": 85000, "image": "bali.jpg"},


    # ======================
    # 🏔 MOUNTAIN (Adventure)
    # ======================

    # Low Budget (≤10k)
    {"name": "Mussoorie", "country": "India", "type": "mountain", "budget": 7000, "image": "muss.png"},
    {"name": "McLeod Ganj", "country": "India", "type": "mountain", "budget": 8500, "image": "mc.png"},

    # Mid Budget
    {"name": "Manali", "country": "India", "type": "mountain", "budget": 12000, "image": "manali.png"},

    # High / Premium
    {"name": "Banff", "country": "Canada", "type": "mountain", "budget": 75000, "image": "banff.png"},
    {"name": "Zermatt", "country": "Switzerland", "type": "mountain", "budget": 80000, "image": "zermatt.png"},
    {"name": "Shimla", "country": "India", "type": "mountain", "budget": 10000, "image": "shimla.png"},
{"name": "Queenstown", "country": "New Zealand", "type": "mountain", "budget": 85000, "image": "queens.pmg"},


    # ======================
    # 🏙 CITY (Explore)
    # ======================

    # Low Budget (≤10k)
    {"name": "Jaipur", "country": "India", "type": "city", "budget": 6000, "image": "jaipur.png"},
    {"name": "Udaipur", "country": "India", "type": "city", "budget": 9000, "image": "udai.png"},

    # High / Premium
    {"name": "Paris", "country": "France", "type": "city", "budget": 70000, "image": "paris.png"},
    {"name": "Tokyo", "country": "Japan", "type": "city", "budget": 85000, "image": "tokyo.png"},
    {"name": "New York", "country": "USA", "type": "city", "budget": 90000, "image": "new.png"},
    {"name": "Rome", "country": "Italy", "type": "city", "budget": 65000, "image": "dubai.png"},
{"name": "Dubai", "country": "UAE", "type": "city", "budget": 55000, "image": "rome.png"},
]

DESTINATION_RECOMMENDATIONS = {

    # 🌴 BEACH DESTINATIONS
    "Gokarna": {
        "places": [
            "Om Beach",
            "Kudle Beach",
            "Mahabaleshwar Temple",
            "Half Moon Beach"
        ],
        "stays": {
            "budget": [
                "Zostel Gokarna",
                "Namaste Café & Huts"
            ],
            "comfort": [
                "Kudle Beach View Resort",
                "SwaSwara Retreat"
            ],
            "premium": [
                "Evolve Back Gokarna",
                "SwaSwara Luxury Villas"
            ]
        }
    },
    # ---------- NEW RECOMMENDATIONS ----------

"Phuket": {
    "places": [
        "Patong Beach",
        "Phi Phi Islands",
        "Big Buddha",
        "Phuket Old Town"
    ],
    "stays": {
        "budget": ["Lub d Hostel", "Bodega Hostel"],
        "comfort": ["Holiday Inn Resort", "The Village Coconut Island"],
        "premium": ["Amari Phuket", "Sri Panwa Villas"]
    }
},

"Pondicherry": {
    "places": [
        "Promenade Beach",
        "Auroville",
        "French Quarter",
        "Paradise Beach"
    ],
    "stays": {
        "budget": ["Zostel Pondicherry", "Vedanta Wake Up"],
        "comfort": ["Le Dupleix", "Villa Shanti"],
        "premium": ["The Promenade Hotel", "Palais de Mahe"]
    }
},

"Shimla": {
    "places": [
        "Mall Road",
        "Kufri",
        "Jakhoo Temple",
        "Christ Church"
    ],
    "stays": {
        "budget": ["Zostel Shimla", "Hotel Victory"],
        "comfort": ["Snow Valley Resort", "Hotel Willow Banks"],
        "premium": ["Wildflower Hall", "Oberoi Cecil"]
    }
},

"Queenstown": {
    "places": [
        "Lake Wakatipu",
        "Skyline Gondola",
        "Milford Sound",
        "Shotover Jet"
    ],
    "stays": {
        "budget": ["Nomads Hostel", "Haka Lodge"],
        "comfort": ["Copthorne Hotel", "Scenic Suites"],
        "premium": ["Matakauri Lodge", "Hilton Queenstown"]
    }
},

"Rome": {
    "places": [
        "Colosseum",
        "Vatican City",
        "Trevi Fountain",
        "Roman Forum"
    ],
    "stays": {
        "budget": ["The Beehive", "Generator Rome"],
        "comfort": ["Hotel Artemide", "Hotel Nazionale"],
        "premium": ["Hotel Hassler", "Rome Cavalieri"]
    }
},

"Dubai": {
    "places": [
        "Burj Khalifa",
        "Desert Safari",
        "Palm Jumeirah",
        "Dubai Marina"
    ],
    "stays": {
        "budget": ["Rove Downtown", "Citymax Hotel"],
        "comfort": ["Hilton Garden Inn", "Rose Rayhaan"],
        "premium": ["Atlantis The Palm", "Burj Al Arab"]
    }
},

    "Varkala": {
        "places": [
            "Varkala Cliff",
            "Papanasam Beach",
            "Sivagiri Mutt",
            "Black Sand Beach"
        ],
        "stays": {
            "budget": [
                "Zostel Varkala",
                "Lost Hostel"
            ],
            "comfort": [
                "Gateway Varkala",
                "B’Canti Boutique Beach Resort"
            ],
            "premium": [
                "Clafouti Beach Resort",
                "Aveda Retreat"
            ]
        }
    },

    "Goa": {
        "places": [
            "Baga & Calangute Beach",
            "Fort Aguada",
            "Old Goa Churches",
            "Dudhsagar Waterfalls"
        ],
        "stays": {
            "budget": [
                "Zostel Goa",
                "The Funky Monkey Hostel"
            ],
            "comfort": [
                "Santana Beach Resort",
                "La Cabana Beach Resort"
            ],
            "premium": [
                "Taj Fort Aguada",
                "W Goa Vagator"
            ]
        }
    },

    "Bali": {
        "places": [
            "Ubud Rice Terraces",
            "Uluwatu Temple",
            "Kuta Beach",
            "Tegallalang"
        ],
        "stays": {
            "budget": [
                "Puri Garden Hostel",
                "The Farm Hostel"
            ],
            "comfort": [
                "The Kayon Jungle Resort",
                "Adiwana Resort"
            ],
            "premium": [
                "Four Seasons Bali",
                "Alila Villas Uluwatu"
            ]
        }
    },

    "Maldives": {
        "places": [
            "Coral Reef Snorkeling",
            "Bioluminescent Beach",
            "Private Sandbanks",
            "Island Hopping"
        ],
        "stays": {
            "budget": [
                "Maafushi Guesthouses",
                "Arena Beach Hotel"
            ],
            "comfort": [
                "Bandos Maldives",
                "Meeru Island Resort"
            ],
            "premium": [
                "Soneva Fushi",
                "Gili Lankanfushi"
            ]
        }
    },

    # 🏔 MOUNTAIN DESTINATIONS
    "Mussoorie": {
        "places": [
            "Kempty Falls",
            "Gun Hill",
            "Mall Road",
            "Camel’s Back Road"
        ],
        "stays": {
            "budget": [
                "Zostel Mussoorie",
                "Hotel Hillview"
            ],
            "comfort": [
                "Fortune Resort Grace",
                "Hotel Madhuban"
            ],
            "premium": [
                "JW Marriott Walnut Grove",
                "Jaypee Residency Manor"
            ]
        }
    },

    "McLeod Ganj": {
        "places": [
            "Dalai Lama Temple",
            "Bhagsu Waterfall",
            "Triund Trek",
            "Namgyal Monastery"
        ],
        "stays": {
            "budget": [
                "Zostel McLeod",
                "Backpackers Inn"
            ],
            "comfort": [
                "Hotel Tibet",
                "Green Hotel"
            ],
            "premium": [
                "Fortune Park Moksha",
                "Hyatt Regency Dharamshala"
            ]
        }
    },

    "Manali": {
        "places": [
            "Solang Valley",
            "Hadimba Temple",
            "Old Manali",
            "Rohtang Pass"
        ],
        "stays": {
            "budget": [
                "Zostel Manali",
                "Backpackers Inn"
            ],
            "comfort": [
                "Apple Country Resort",
                "The Himalayan"
            ],
            "premium": [
                "Span Resort & Spa",
                "ManuAllaya Resort"
            ]
        }
    },

    "Banff": {
        "places": [
            "Banff National Park",
            "Lake Louise",
            "Moraine Lake",
            "Banff Upper Hot Springs"
        ],
        "stays": {
            "budget": [
                "HI Banff Alpine Centre",
                "Samesun Banff"
            ],
            "comfort": [
                "Banff Park Lodge",
                "Elk + Avenue Hotel"
            ],
            "premium": [
                "Fairmont Banff Springs",
                "Rimrock Resort Hotel"
            ]
        }
    },

    "Zermatt": {
        "places": [
            "Matterhorn Viewpoint",
            "Gornergrat Railway",
            "Sunnegga Paradise",
            "Matterhorn Museum"
        ],
        "stays": {
            "budget": [
                "Hotel Bahnhof",
                "Youth Hostel Zermatt"
            ],
            "comfort": [
                "Hotel Alpenhof",
                "Schweizerhof Zermatt"
            ],
            "premium": [
                "Mont Cervin Palace",
                "The Omnia Zermatt"
            ]
        }
    },

    # 🏙 CITY DESTINATIONS
    "Jaipur": {
        "places": [
            "Amber Fort",
            "City Palace",
            "Hawa Mahal",
            "Jantar Mantar"
        ],
        "stays": {
            "budget": [
                "Zostel Jaipur",
                "Hotel Pearl Palace"
            ],
            "comfort": [
                "Alsisar Haveli",
                "Khandela Haveli"
            ],
            "premium": [
                "Rambagh Palace",
                "Jai Mahal Palace"
            ]
        }
    },

    "Udaipur": {
        "places": [
            "City Palace",
            "Lake Pichola",
            "Jag Mandir",
            "Sajjangarh Palace"
        ],
        "stays": {
            "budget": [
                "Zostel Udaipur",
                "Dream Heaven Guesthouse"
            ],
            "comfort": [
                "Jagat Niwas Palace",
                "Udai Kothi"
            ],
            "premium": [
                "Taj Lake Palace",
                "The Oberoi Udaivilas"
            ]
        }
    },

    "Paris": {
        "places": [
            "Eiffel Tower",
            "Louvre Museum",
            "Montmartre",
            "Seine River Cruise"
        ],
        "stays": {
            "budget": [
                "Generator Paris",
                "St Christopher’s Inn"
            ],
            "comfort": [
                "Hotel Le Six",
                "Hotel Fabric"
            ],
            "premium": [
                "Ritz Paris",
                "Le Meurice"
            ]
        }
    },

    "Tokyo": {
        "places": [
            "Shibuya Crossing",
            "Asakusa Temple",
            "Tokyo Skytree",
            "Akihabara"
        ],
        "stays": {
            "budget": [
                "Sakura Hostel",
                "Book and Bed Tokyo"
            ],
            "comfort": [
                "Hotel Gracery Shinjuku",
                "Shibuya Excel Hotel"
            ],
            "premium": [
                "Park Hyatt Tokyo",
                "Aman Tokyo"
            ]
        }
    },

    "New York": {
        "places": [
            "Statue of Liberty",
            "Central Park",
            "Times Square",
            "Brooklyn Bridge"
        ],
        "stays": {
            "budget": [
                "HI NYC Hostel",
                "Pod 39"
            ],
            "comfort": [
                "Hotel Edison",
                "Row NYC"
            ],
            "premium": [
                "The Plaza",
                "The St. Regis New York"
            ]
        }
    }

}



TRAVEL_PLANS = {
    "relax": "beach",
    "adventure": "mountain",
    "explore": "city",
    "culture": "city",
    "nightlife": "city"
}

BANK_BRANCHES = {
    "Udaipur": [
        ("State Bank of India", "Lake Road Branch"),
        ("HDFC Bank", "City Center Branch"),
        ("ICICI Bank", "Court Circle Branch"),
        ("Axis Bank", "Surajpole Branch"),
        ("Bank of Baroda", "Fatehpura Branch"),
        ("Punjab National Bank", "Chetak Circle")
    ],

    "Goa": [
        ("SBI", "Panaji Main Branch"),
        ("HDFC Bank", "Mapusa Market Road"),
        ("ICICI Bank", "Baga Beach Road"),
        ("Axis Bank", "Margao Branch"),
        ("Kotak Mahindra Bank", "Candolim Road"),
        ("Bank of India", "Vasco Da Gama")
    ],

    "Manali": [
        ("SBI", "Mall Road Branch"),
        ("HDFC Bank", "Old Manali Road"),
        ("PNB", "Bus Stand Branch"),
        ("Axis Bank", "Hadimba Road"),
        ("ICICI Bank", "Model Town"),
        ("Bank of Baroda", "Kullu-Manali Highway")
    ],

    "Shimla": [
        ("SBI", "The Mall Road"),
        ("HDFC Bank", "Lakkar Bazaar"),
        ("ICICI Bank", "Cart Road"),
        ("Axis Bank", "Sanjauli"),
        ("PNB", "Ridge Branch"),
        ("Canara Bank", "Summer Hill")
    ],

    "Pondicherry": [
        ("Indian Bank", "Mission Street"),
        ("SBI", "White Town"),
        ("HDFC Bank", "Heritage Road"),
        ("ICICI Bank", "Anna Salai"),
        ("Axis Bank", "Beach Road"),
        ("Bank of Baroda", "MG Road")
    ],

    "Rome": [
        ("UniCredit Bank", "Via Nazionale"),
        ("Intesa Sanpaolo", "Piazza Venezia"),
        ("Banca Monte dei Paschi", "Trastevere"),
        ("BNL Bank", "Colosseum Area"),
        ("Banco BPM", "Vatican Road"),
        ("Credito Emiliano", "Trevi District")
    ],

    "Dubai": [
        ("Emirates NBD", "Downtown Branch"),
        ("ADCB", "Dubai Marina"),
        ("Mashreq Bank", "Jumeirah Road"),
        ("RAKBANK", "Business Bay"),
        ("Dubai Islamic Bank", "Deira Branch"),
        ("HSBC UAE", "Mall of Emirates")
    ],

    "Phuket": [
        ("Bangkok Bank", "Patong Branch"),
        ("Kasikorn Bank", "Old Town"),
        ("Siam Commercial Bank", "Kata Beach"),
        ("Krungsri Bank", "Central Phuket"),
        ("TMBThanachart Bank", "Chalong Bay"),
        ("Government Savings Bank", "Rawai")
    ],

    "Queenstown": [
        ("ANZ Bank", "Camp Street"),
        ("Westpac", "Shotover Street"),
        ("BNZ", "Lakefront Branch"),
        ("ASB Bank", "Frankton Road"),
        ("Kiwibank", "Downtown Queenstown"),
        ("TSB Bank", "Queenstown Mall")
    ]
}

# =========================
# DATABASE
# =========================
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            destination TEXT,
            budget INTEGER,
            days INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        destination TEXT,
        budget INTEGER,
        days INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER,
        amount INTEGER,
        method TEXT,
        transaction_id TEXT,
        status TEXT,
        paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (booking_id) REFERENCES booking(id)
    )
""")



    conn.commit()
    conn.close()


def login_required():
    return "user_id" in session


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            abort(403)
        return f(*args, **kwargs)
    return decorated_function



# =========================
# ROUTES
# =========================
def calculate_pricing(trip):
    budget = int(trip["budget"])
    days = int(trip["days"])
    group_type = trip.get("group_type", "solo")
    budget_range = trip.get("budget_range", "budget")

    # 🔧 UPDATED service charge
    service_charge = days * 200   # <-- CHANGED FROM 500

    voucher_data = apply_vouchers(
        budget=budget,
        days=days,
        group_type=group_type,
        budget_range=budget_range
    )

    total_amount = budget + service_charge - voucher_data["total_discount"]

    return {
        "budget": budget,
        "days": days,
        "service_charge": service_charge,
        "voucher_data": voucher_data,
        "total_amount": total_amount
    }



@app.route("/")
def landing():
    return render_template("landing.html", theme="sunrise",nav_theme="nav-teal")


@app.route("/about")
def about():
    return render_template("about.html", theme="calm",nav_theme="nav-blue")


# ---------- AUTH ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip()
        password_raw = request.form["password"]

        # --------------------
        # EMAIL VALIDATION
        # --------------------
        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        if not re.match(email_pattern, email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        # --------------------
        # PASSWORD VALIDATION
        # --------------------
        if len(password_raw) < 10 or len(password_raw) > 16:
            flash("Password must be between 10 and 16 characters.", "error")
            return redirect(url_for("register"))

        if " " in password_raw:
            flash("Password must not contain spaces.", "error")
            return redirect(url_for("register"))

        # --------------------
        # HASH PASSWORD
        # --------------------
        password = generate_password_hash(password_raw)

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already registered.", "error")

        finally:
            conn.close()

    return render_template(
        "register.html",
        theme="auth",
        nav_theme="nav-red"
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"]

        # --------------------
        # BASIC VALIDATION
        # --------------------
        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        if not re.match(email_pattern, email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("login"))

        if len(password) < 10 or len(password) > 16:
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        # --------------------
        # ADMIN LOGIN (UNCHANGED)
        # --------------------
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            session["admin_name"] = "Admin"

            flash("Admin logged in successfully.", "success")
            return redirect(url_for("admin_dashboard"))

        # --------------------
        # USER LOGIN
        # --------------------
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template(
        "login.html",
        theme="auth",
        nav_theme="nav-indigo"
    )

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("login"))


# ---------- USER DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()
    trips = conn.execute(
        "SELECT * FROM trips WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()
    conn.close()

    return render_template("dashboard.html", theme="dashboard", trips=trips,nav_theme="nav-red")


# ---------- ADMIN DASHBOARD ----------
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    conn = get_db()

    total_users = conn.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    total_trips = conn.execute(
        "SELECT COUNT(*) FROM bookings"
    ).fetchone()[0]
    
    top_destination = conn.execute("""
    SELECT destination, COUNT(*) as count
    FROM bookings
    GROUP BY destination
    ORDER BY count DESC
    LIMIT 1
    """).fetchone()

    top_destination = top_destination["destination"] if top_destination else None


    cancelled_trips = conn.execute(
        """
        SELECT COUNT(*)
        FROM bookings
        WHERE LOWER(status) = 'cancelled'
        """
    ).fetchone()[0]

    conn.close()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_trips=total_trips,
        cancelled_trips=cancelled_trips,nav_theme="nav-teal"
    )




# ---------- PLAN ----------
@app.route("/plan")
def trip_input():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("trip_input.html", theme="about",nav_theme="nav-purple")


# ---------- DESTINATIONS ----------
@app.route("/destinations", methods=["GET", "POST"])
def destinations():

    if request.method == "POST":

        BUDGET_RANGES = {
            "budget": 10000,
            "comfort": 20000,
            "premium": 40000,
            "luxury": 100000
        }

        budget_range = request.form.get("budget_range")
        group_type = request.form.get("group_type")
        days = int(request.form.get("days"))
        plan = request.form.get("type")

        max_budget = BUDGET_RANGES.get(budget_range, 10000)

        # Save once, reuse everywhere
        session["max_budget"] = max_budget
        session["days"] = days
        session["plan"] = plan
        session["group_type"] = group_type

        travel_type = TRAVEL_PLANS.get(plan)

        results = [
            d for d in DESTINATIONS
            if d["type"] == travel_type and d["budget"] <= max_budget
        ]

        ai_flashes = generate_ai_flash(max_budget, days, plan)

        return render_template(
            "destinations.html",
            theme="explore",
            destinations=results,
            days=days,
            max_budget=max_budget,
            ai_flashes=ai_flashes,
            DESTINATION_RECOMMENDATIONS=DESTINATION_RECOMMENDATIONS
        )

    return redirect(url_for("trip_input"))



# ---------- ITINERARY ----------
@app.route("/itinerary", methods=["GET", "POST"])
def itinerary():
    if not login_required():
        return redirect(url_for("login"))

    # ---------- HANDLE POST ----------
    if request.method == "POST":
        trip = {
            "destination": request.form["destination"],
            "budget": int(request.form["budget"]),
            "days": int(request.form["days"])
        }

        session["current_trip"] = trip

    # ---------- LOAD FROM SESSION ----------
    trip = session.get("current_trip")
    if not trip:
        flash("No active trip found.", "error")
        return redirect(url_for("dashboard"))

    # ---------- GENERATE DAY-WISE ITINERARY (ADDITIVE ONLY) ----------
    visuals_cycle = [
        "visual-arrival",
        "visual-explore",
        "visual-relax",
        "visual-adventure"
    ]

    per_day_budget = trip["budget"] // trip["days"]

    itinerary_plan = []
    for day in range(1, trip["days"] + 1):
        itinerary_plan.append({
            "day": day,
            "title": f"Day {day} Experience",
            "description": "Explore local attractions, enjoy food, and relax at your own pace.",
            "budget": per_day_budget,
            "visual": random.choice(visuals_cycle)
        })

    # ---------- RENDER ----------
    return render_template(
        "itinerary.html",
        trip=trip,
        itinerary=itinerary_plan,
        theme="calm",nav_theme="nav-blue"
    )



# ---------- SAVE TRIP ----------
@app.route("/save_trip", methods=["POST"])
def save_trip():
    if not login_required():
        return redirect(url_for("login"))

    trip = session.get("current_trip")
    if not trip:
        flash("No trip to save.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    conn.execute(
        "INSERT INTO trips (user_id, destination, budget, days) VALUES (?, ?, ?, ?)",
        (
            session["user_id"],
            trip["destination"],
            trip["budget"],
            trip["days"]
        )
    )
    conn.commit()
    conn.close()

    flash("Trip saved successfully!", "success")
    return redirect(url_for("dashboard"))


# ---------- PDF ----------
@app.route("/download_pdf")
def download_pdf():
    trip = session.get("current_trip")
    if not trip:
        flash("No trip found to export.", "error")
        return redirect(url_for("dashboard"))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    # ---------- TITLE ----------
    elements.append(
        Paragraph(
            f"<b>TripTactix Travel Brochure</b>",
            styles["Title"]
        )
    )
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f"<b>{trip['destination']}</b>",
            styles["Heading1"]
        )
    )
    elements.append(Spacer(1, 20))

    # ---------- OVERVIEW ----------
    elements.append(
        Paragraph("<b>Trip Overview</b>", styles["Heading2"])
    )
    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f"""
            <b>Destination:</b> {trip['destination']}<br/>
            <b>Duration:</b> {trip['days']} days<br/>
            <b>Planned Budget:</b> ₹{trip['budget']}
            """,
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 25))

    # ---------- ITINERARY ----------
    elements.append(
        Paragraph("<b>Day-wise Itinerary</b>", styles["Heading2"])
    )
    elements.append(Spacer(1, 10))

    for day in range(1, int(trip["days"]) + 1):
        elements.append(
            Paragraph(f"<b>Day {day}</b>", styles["Heading3"])
        )
        elements.append(Spacer(1, 4))

        elements.append(
            Paragraph(
                "Explore local attractions, enjoy regional cuisine, "
                "and relax at your own pace. This day is designed to balance "
                "experiences with comfort.",
                styles["Normal"]
            )
        )
        elements.append(Spacer(1, 15))

    # ---------- TRAVEL TIPS ----------
    elements.append(Spacer(1, 20))
    elements.append(
        Paragraph("<b>Travel Tips</b>", styles["Heading2"])
    )
    elements.append(Spacer(1, 8))

    tips = [
        "Carry a copy of your booking and ID proof.",
        "Plan local travel in advance for better budgeting.",
        "Keep emergency contacts and essentials handy.",
        "Respect local culture and travel responsibly."
    ]

    for tip in tips:
        elements.append(
            Paragraph(f"• {tip}", styles["Normal"])
        )

    # ---------- FOOTER ----------
    elements.append(Spacer(1, 30))
    elements.append(
        Paragraph(
            "<i>This brochure was generated by TripTactix for planning purposes. "
            "All details are indicative.</i>",
            styles["Italic"]
        )
    )

    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{trip['destination']}_travel_brochure.pdf",
        mimetype="application/pdf"
    )


# ---------- AI FLASH ----------
def generate_ai_flash(budget, days, plan):
    flashes = []

    # Budget intelligence
    if budget < 15000:
        flashes.append({
            "title": "Tight Budget",
            "message": "Short trips or nearby destinations will give you the best value."
        })

    elif budget <= 50000:
        flashes.append({
            "title": "Balanced Budget",
            "message": "You have flexibility for comfort and experiences."
        })

    else:
        flashes.append({
            "title": "Premium Budget",
            "message": "Luxury stays and international trips are within reach."
        })

    # Duration intelligence
    if days <= 3:
        flashes.append({
            "title": "Quick Getaway",
            "message": "Perfect for stress-free travel without burnout."
        })
    elif days >= 7:
        flashes.append({
            "title": "Extended Trip",
            "message": "You’ll have time to explore beyond tourist hotspots."
        })

    # Travel style intelligence
    style_map = {
        "relax": "Calm, low-effort experiences suit your plan.",
        "adventure": "High-energy destinations will maximize excitement.",
        "explore": "Cultural and city experiences will shine."
    }

    flashes.append({
        "title": "Travel Style Insight",
        "message": style_map.get(plan, "Choose what excites you most.")
    })

    return flashes

def chatbot_response(message):
    message = (message or "").strip()

    if not message:
        return "Hi! 👋 Ask me about bookings, budgets, payments, or destinations."

    try:
        response = client.responses.create(
            model="gpt-4.1-mini",
            input=(
                "You are TripTactix, a helpful travel planning assistant. "
                "Answer naturally and specifically. Do not repeat greetings.\n\n"
                f"User: {message}\nAssistant:"
            )
        )

        print("USING OPENAI FOR:", message)
        return response.output_text.strip()

    except Exception as e:
        print("OPENAI ERROR:", e)
        print("FALLBACK USED")

        intent = detect_intent(message)
        responses = OFFLINE_KNOWLEDGE.get(intent, OFFLINE_KNOWLEDGE["default"])
        return random.choice(responses)

@app.route("/chat", methods=["GET", "POST"])
def chat():
    response = None

    if request.method == "POST":
        user_message = request.form["message"]
        response = chatbot_response(user_message)

    return render_template("chat.html", response=response)


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("Admin logged out.", "success")
    return redirect(url_for("login"))

@app.route("/admin/users")
@admin_required
def admin_users():
    conn = get_db()
    users = conn.execute("""
    SELECT
        u.id,
        u.name,
        u.email,
        u.is_active,
        COUNT(b.id) AS trip_count
    FROM users u
    LEFT JOIN bookings b ON u.id = b.user_id
    GROUP BY u.id
""").fetchall()

    return render_template("admin/users.html", users=users)


@app.route("/admin/trips")
@admin_required
def admin_trips():
    conn = get_db()
    trips = conn.execute("""
        SELECT b.id, u.name, b.destination,
               b.budget, b.days, b.status
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        ORDER BY b.created_at DESC
    """).fetchall()
    conn.close()

    return render_template("admin/trips.html", trips=trips)


@app.route("/admin/delete-trip/<int:trip_id>", methods=["POST"])
@admin_required
def admin_delete_trip(trip_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM bookings WHERE id = ?",
        (trip_id,)
    )
    conn.commit()
    conn.close()

    flash("Trip deleted by admin.", "success")
    return redirect(url_for("admin_trips"))

@app.route("/admin/analytics")
@admin_required
def admin_analytics():
    conn = get_db()

    trips_per_destination = conn.execute("""
        SELECT destination, COUNT(*) as trip_count
        FROM bookings
        GROUP BY destination
        ORDER BY trip_count DESC
    """).fetchall()

    avg_budget = conn.execute("""
    SELECT AVG(budget) FROM bookings
    """).fetchone()[0] or 0

    conn.close()

    return render_template(
        "admin/analytics.html",
        trips_per_destination=trips_per_destination,
        avg_budget=avg_budget
    )

@app.route("/payment", methods=["GET", "POST"])
def payment():
    if not login_required():
        return redirect(url_for("login"))

    trip = session.get("current_trip")
    if not trip:
        flash("No active booking found.", "error")
        return redirect(url_for("dashboard"))

    pricing = calculate_pricing(trip)

    if request.method == "POST":
        method = request.form.get("method")

        if not method:
            flash("Please select a payment method.", "error")
            return redirect(url_for("payment"))

        booking_id = int(time.time())
        conn = get_db()

        # =========================
        # 🏦 OFFLINE PAYMENT
        # =========================
        if method == "Offline":

            conn.execute("""
                INSERT INTO bookings (id, user_id, destination, budget, days, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                booking_id,
                session["user_id"],
                trip["destination"],
                trip["budget"],
                trip["days"],
                "pending"
            ))

            conn.commit()
            conn.close()

            session["booking_id"] = booking_id

            flash("Offline payment selected. Booking pending verification.", "info")
            return redirect(url_for("offline_payment"))

        # =========================
        # 💳 STRIPE PAYMENT
        # =========================

        # save booking as pending first
        conn.execute("""
            INSERT INTO bookings (id, user_id, destination, budget, days, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            booking_id,
            session["user_id"],
            trip["destination"],
            trip["budget"],
            trip["days"],
            "pending"
        ))

        conn.commit()
        conn.close()

        # save for success route
        session["booking_id"] = booking_id
        session["paid_amount"] = pricing["total_amount"]

        # create stripe checkout session
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{
                "price_data": {
                    "currency": "inr",
                    "product_data": {
                        "name": f"Trip to {trip['destination']}",
                    },
                    "unit_amount": pricing["total_amount"] * 100,
                },
                "quantity": 1,
            }],
            mode="payment",
            success_url=url_for("stripe_success", _external=True),
            cancel_url=url_for("stripe_cancel", _external=True),
        )

        return redirect(checkout_session.url)

    return render_template(
        "payment.html",
        booking=trip,
        total_amount=pricing["total_amount"],
        theme="about",
        nav_theme="nav-blue"
    )

@app.route("/stripe-success")
def stripe_success():
    if not login_required():
        return redirect(url_for("login"))

    booking_id = session.get("booking_id")
    trip = session.get("current_trip")

    if not booking_id:
        return redirect(url_for("dashboard"))

    conn = get_db()

    conn.execute("""
        UPDATE bookings
        SET status = 'confirmed'
        WHERE id = ?
    """, (booking_id,))

    conn.execute("""
        INSERT INTO payments (booking_id, amount, method, transaction_id, status)
        VALUES (?, ?, ?, ?, ?)
    """, (
        booking_id,
        session.get("paid_amount"),
        "stripe",
        str(uuid.uuid4()),
        "success"
    ))

    conn.commit()
    conn.close()

    session["payment_status"] = "success"

    ticket_pdf = generate_ticket_pdf(
        trip,
        booking_id,
        session.get("paid_amount")
    )

    session["ticket_pdf"] = ticket_pdf.getvalue()

    return redirect(url_for("confirmation"))


@app.route("/stripe-cancel")
def stripe_cancel():
    flash("Payment cancelled.", "error")
    return redirect(url_for("payment"))

@app.route("/offline-payment")
def offline_payment():
    if not login_required():
        return redirect(url_for("login"))

    booking_id = session.get("booking_id")
    if not booking_id:
        return redirect(url_for("dashboard"))

    conn = get_db()
    booking = conn.execute(
        "SELECT destination FROM bookings WHERE id=?",
        (booking_id,)
    ).fetchone()
    conn.close()

    destination = booking["destination"]

    banks = BANK_BRANCHES.get(destination, [])
    banks = random.sample(banks, min(3, len(banks)))

    return render_template(
        "offline_payment.html",
        booking_id=booking_id,
        banks=banks,
        destination=destination
    )


@app.route("/confirmation")
def confirmation():
    if not login_required():
        return redirect(url_for("login"))

    booking_id = session.get("booking_id")
    trip = session.get("current_trip")

    if not booking_id or not trip:
        flash("No confirmed booking found.", "error")
        return redirect(url_for("dashboard"))

    return render_template(
        "confirmation.html",
        trip=trip,
        booking_id=booking_id,
        theme="about",nav_theme="nav-indigo"
    )

def generate_ticket_pdf(trip, booking_id, paid_amount):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    # ---------- HEADER ----------
    elements.append(
        Paragraph("<b>TripTactix Travel Ticket</b>", styles["Title"])
    )
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            "<i>Your confirmed travel pass</i>",
            styles["Italic"]
        )
    )
    elements.append(Spacer(1, 25))

    # ---------- BOOKING INFO ----------
    elements.append(Paragraph("<b>Booking Details</b>", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f"""
            <b>Booking ID:</b> {booking_id}<br/>
            <b>Destination:</b> {trip['destination']}<br/>
            <b>Duration:</b> {trip['days']} days<br/>
            <b>Total Paid:</b> ₹{paid_amount}
            """,
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 25))

    # ---------- TRAVEL NOTE ----------
    elements.append(Paragraph("<b>Important Notes</b>", styles["Heading3"]))
    elements.append(Spacer(1, 6))

    notes = [
        "Carry a valid ID along with this ticket.",
        "Arrive early to avoid last-minute issues.",
        "This ticket is digitally generated and valid without signature."
    ]

    for note in notes:
        elements.append(Paragraph(f"• {note}", styles["Normal"]))

    # ---------- FOOTER ----------
    elements.append(Spacer(1, 30))
    elements.append(
        Paragraph(
            "<i>Generated by TripTactix • Safe travels ✨</i>",
            styles["Italic"]
        )
    )

    doc.build(elements)
    buffer.seek(0)
    return buffer



@app.route("/download-ticket")
def download_ticket():
    if not login_required():
        return redirect(url_for("login"))

    ticket_data = session.get("ticket_pdf")
    booking_id = session.get("booking_id")

    if not ticket_data:
        flash("Ticket not found.", "error")
        return redirect(url_for("dashboard"))

    return send_file(
        io.BytesIO(ticket_data),
        as_attachment=True,
        download_name=f"TripTactix_ticket_{booking_id}.pdf",
        mimetype="application/pdf"
    )


@app.route("/download-receipt/<int:booking_id>")
def download_receipt(booking_id):
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()
    payment = conn.execute("""
        SELECT p.*, b.destination, b.budget, b.days, u.name
        FROM payments p
        JOIN bookings b ON p.booking_id = b.id
        JOIN users u ON b.user_id = u.id
        WHERE b.id = ? AND b.user_id = ?
    """, (booking_id, session["user_id"])).fetchone()
    conn.close()

    if not payment:
        flash("Receipt not found.", "error")
        return redirect(url_for("dashboard"))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    # ---------- HEADER ----------
    elements.append(
        Paragraph("<b>TripTactix Payment Receipt</b>", styles["Title"])
    )
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            "<i>Proof of successful transaction</i>",
            styles["Italic"]
        )
    )
    elements.append(Spacer(1, 25))

    # ---------- CUSTOMER DETAILS ----------
    elements.append(Paragraph("<b>Customer Details</b>", styles["Heading2"]))
    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f"""
            <b>Name:</b> {payment['name']}<br/>
            <b>Destination:</b> {payment['destination']}<br/>
            <b>Trip Duration:</b> {payment['days']} days
            """,
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 20))

    # ---------- PAYMENT DETAILS ----------
    elements.append(Paragraph("<b>Payment Information</b>", styles["Heading2"]))
    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f"""
            <b>Amount Paid:</b> ₹{payment['amount']}<br/>
            <b>Payment Method:</b> {payment['method'].capitalize()}<br/>
            <b>Transaction ID:</b> {payment['transaction_id']}
            """,
            styles["Normal"]
        )
    )

    # ---------- FOOTER ----------
    elements.append(Spacer(1, 30))
    elements.append(
        Paragraph(
            "<i>This receipt was generated digitally by TripTactix. "
            "No signature is required.</i>",
            styles["Italic"]
        )
    )

    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "<i>Thank you for choosing TripTactix. Safe travels ✨</i>",
            styles["Italic"]
        )
    )

    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"TripTactix_receipt_{booking_id}.pdf",
        mimetype="application/pdf"
    )



@app.route("/booking", methods=["GET", "POST"])
def booking():
    if not login_required():
        return redirect(url_for("login"))

    trip = session.get("current_trip")
    if not trip:
        flash("No active trip found.", "error")
        return redirect(url_for("dashboard"))

    # ---------------------------
    # BASE DATA
    # ---------------------------
    budget = int(trip["budget"])
    days = int(trip["days"])
    group_type = trip.get("group_type", "solo")
    budget_range = trip.get("budget_range", "budget")

    # ---------------------------
    # SERVICE CHARGES
    # ---------------------------
    service_charge = min(days * 200, 2000)

    # ---------------------------
    # VOUCHERS (SAFE)
    # ---------------------------
    voucher_data = apply_vouchers(
        budget=budget,
        days=days,
        group_type=group_type,
        budget_range=budget_range
    )

    # ---------------------------
    # FINAL PAYABLE
    # ---------------------------
    total_amount = budget + service_charge - voucher_data["total_discount"]

    # ---------------------------
    # SAVE TRIP
    # ---------------------------
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            """
            INSERT INTO trips (user_id, destination, budget, days)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["user_id"],
                trip["destination"],
                budget,
                days
            )
        )
        conn.commit()
        conn.close()
        flash("Trip saved successfully!", "success")

    return render_template(
        "booking.html",
        trip=trip,
        service_charge=service_charge,
        voucher_data=voucher_data,
        total_amount=total_amount,
        theme="about"
    )


@app.route('/my_trips')
def my_trips():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            destination,
            budget,
            days,
            status,
            created_at
        FROM bookings
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    trips = cursor.fetchall()
    conn.close()

    return render_template('my_trips.html', trips=trips)

@app.route('/cancel_trip/<int:booking_id>', methods=['POST'])
def cancel_trip(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1️⃣ Verify booking belongs to user and is cancellable
    cursor.execute("""
        SELECT id, budget, status
        FROM bookings
        WHERE id = ? AND user_id = ?
    """, (booking_id, user_id))

    booking = cursor.fetchone()

    if not booking or booking['status'].lower() != 'confirmed':
        conn.close()
        flash('Trip cannot be cancelled.', 'error')
        return redirect(url_for('my_trips'))

    refund_amount = booking['budget']

    # 2️⃣ Update booking status
    cursor.execute("""
        UPDATE bookings
        SET status = 'CANCELLED'
        WHERE id = ?
    """, (booking_id,))

    # 3️⃣ Insert refund record
    cursor.execute("""
        INSERT INTO payments (booking_id, amount, method, status)
        VALUES (?, ?, ?, ?)
    """, (booking_id, refund_amount, 'refund', 'REFUNDED'))

    conn.commit()
    conn.close()

    flash('Trip cancelled successfully. Refund initiated.', 'success')
    return redirect(url_for('my_trips'))

@app.route("/admin/activate-user/<int:user_id>", methods=["POST"])
@admin_required
def activate_user(user_id):
    conn = get_db()
    conn.execute(
        "UPDATE users SET is_active = 1 WHERE id = ?",
        (user_id,)
    )
    conn.commit()

    # DEBUG
    row = conn.execute(
        "SELECT is_active FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    print("DEBUG is_active =", row[0])

    conn.close()
    return redirect("/admin/users")

@app.route("/admin/deactivate-user/<int:user_id>", methods=["POST"])
@admin_required
def deactivate_user(user_id):
    conn = get_db()
    conn.execute(
        "UPDATE users SET is_active = 0 WHERE id = ?",
        (user_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/users")

def apply_vouchers(budget, days, group_type=None, budget_range=None):
    discounts = []
    total_discount = 0
    max_allowed = int(budget * 0.3)

    # ---------------------------
    # SAFE DEFAULT BUDGET RANGE
    # ---------------------------
    if not budget_range:
        if budget <= 10000:
            budget_range = "budget"
        elif budget <= 20000:
            budget_range = "comfort"
        elif budget <= 40000:
            budget_range = "premium"
        else:
            budget_range = "luxury"

    # ---------------------------
    # BUDGET-BASED VOUCHER
    # ---------------------------
    budget_vouchers = {
        "budget": ("SAVE10", 0.10, 1500),
        "comfort": ("SAVE15", 0.15, 2500),
        "premium": ("SAVE20", 0.20, 5000),
        "luxury": ("VIPSAVE", 0.25, 8000),
    }

    code, percent, cap = budget_vouchers[budget_range]
    amount = min(int(budget * percent), cap)
    discounts.append((code, amount))
    total_discount += amount

    # ---------------------------
    # GROUP VOUCHER
    # ---------------------------
    group_discounts = {
        "couple": 1000,
        "family": 2000,
        "friends": 1500,
    }

    if group_type in group_discounts:
        amt = group_discounts[group_type]
        discounts.append(("GROUPBONUS", amt))
        total_discount += amt

    # ---------------------------
    # DURATION VOUCHER
    # ---------------------------
    if days >= 7:
        discounts.append(("LONGSTAY_PLUS", 2000))
        total_discount += 2000
    elif days >= 5:
        discounts.append(("LONGSTAY", 1000))
        total_discount += 1000

    # ---------------------------
    # SAFETY CAP
    # ---------------------------
    if total_discount > max_allowed:
        total_discount = max_allowed

    final_price = budget - total_discount

    return {
        "discounts": discounts,
        "total_discount": total_discount,
        "final_price": final_price
    }

@app.route("/email-preview")
def email_preview():
    if not login_required():
        return redirect(url_for("login"))

    booking_id = session.get("booking_id")
    if not booking_id:
        flash("No booking found.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()

    user = conn.execute(
        "SELECT name, email FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()

    booking = conn.execute(
        "SELECT * FROM bookings WHERE id=?",
        (booking_id,)
    ).fetchone()

    conn.close()

    return render_template(
        "email_preview.html",
        name=user["name"],
        email=user["email"],
        booking_id=booking["id"],
        destination=booking["destination"],
        days=booking["days"],
        amount=session.get("paid_amount", 0),
        sent_at=time.strftime("%d %b %Y, %I:%M %p")
    )

@app.route("/delete-booking/<int:booking_id>", methods=["POST"])
def delete_booking(booking_id):
    if not login_required():
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute(
        "DELETE FROM bookings WHERE id=? AND user_id=?",
        (booking_id, session["user_id"])
    )
    conn.commit()
    conn.close()

    flash("Trip deleted successfully.", "success")
    return redirect(url_for("my_trips"))

# =========================
# START
# =========================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
@app.context_processor
def inject_app_name():
    return dict(app_name="TripTactix")
