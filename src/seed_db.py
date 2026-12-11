"""Seed MongoDB with synthetic customer-support records."""
from dotenv import load_dotenv
from pymongo import MongoClient
import os

load_dotenv()
uri = os.getenv("MONGODB_URI")
if not uri:
    raise RuntimeError("Set MONGODB_URI in .env")
client = MongoClient(uri, serverSelectionTimeoutMS=10000)
client.admin.command("ping")
db = client["customer_support"]

customers = [
    {"customer_id":"CUST1001","name":"Aarav Sharma","email":"aarav@example.test","tier":"Gold"},
    {"customer_id":"CUST1002","name":"Diya Reddy","email":"diya@example.test","tier":"Silver"},
    {"customer_id":"CUST1003","name":"Kabir Patel","email":"kabir@example.test","tier":"Standard"},
    {"customer_id":"CUST1004","name":"Anaya Iyer","email":"anaya@example.test","tier":"Gold"},
    {"customer_id":"CUST1005","name":"Ishaan Khan","email":"ishaan@example.test","tier":"Standard"},
    {"customer_id":"CUST1006","name":"Meera Nair","email":"meera@example.test","tier":"Silver"},
    {"customer_id":"CUST1007","name":"Arjun Das","email":"arjun@example.test","tier":"Standard"},
    {"customer_id":"CUST1008","name":"Sara Thomas","email":"sara@example.test","tier":"Gold"},
    {"customer_id":"CUST1009","name":"Vihaan Gupta","email":"vihaan@example.test","tier":"Silver"},
    {"customer_id":"CUST1010","name":"Tara Rao","email":"tara@example.test","tier":"Standard"},
]
orders = [
    {"order_id":"ORD1001","customer_id":"CUST1001","item":"Wireless Headphones","amount":2999,"currency":"INR","status":"Delivered","order_date":"2026-11-18","return_window_days":7},
    {"order_id":"ORD1002","customer_id":"CUST1001","item":"Laptop Stand","amount":1499,"currency":"INR","status":"Shipped","order_date":"2026-11-23","return_window_days":7},
    {"order_id":"ORD1003","customer_id":"CUST1002","item":"Bluetooth Speaker","amount":2499,"currency":"INR","status":"Processing","order_date":"2026-11-24","return_window_days":7},
    {"order_id":"ORD1004","customer_id":"CUST1003","item":"USB-C Hub","amount":1899,"currency":"INR","status":"Delivered","order_date":"2026-11-12","return_window_days":7},
    {"order_id":"ORD1005","customer_id":"CUST1004","item":"Mechanical Keyboard","amount":4999,"currency":"INR","status":"Delivered","order_date":"2026-11-20","return_window_days":7},
    {"order_id":"ORD1006","customer_id":"CUST1005","item":"Smart Watch","amount":5999,"currency":"INR","status":"Out for delivery","order_date":"2026-11-25","return_window_days":7},
    {"order_id":"ORD1007","customer_id":"CUST1006","item":"Webcam","amount":3299,"currency":"INR","status":"Cancelled","order_date":"2026-11-17","return_window_days":0},
    {"order_id":"ORD1008","customer_id":"CUST1007","item":"Portable SSD","amount":6999,"currency":"INR","status":"Delivered","order_date":"2026-11-10","return_window_days":7},
    {"order_id":"ORD1009","customer_id":"CUST1008","item":"Gaming Mouse","amount":2199,"currency":"INR","status":"Shipped","order_date":"2026-11-24","return_window_days":7},
    {"order_id":"ORD1010","customer_id":"CUST1009","item":"Monitor Arm","amount":2799,"currency":"INR","status":"Processing","order_date":"2026-11-25","return_window_days":7},
    {"order_id":"ORD1011","customer_id":"CUST1010","item":"Power Bank","amount":1799,"currency":"INR","status":"Delivered","order_date":"2026-11-15","return_window_days":7},
    {"order_id":"ORD1012","customer_id":"CUST1002","item":"Phone Case","amount":799,"currency":"INR","status":"Delivered","order_date":"2026-11-21","return_window_days":7},
    {"order_id":"ORD1013","customer_id":"CUST1003","item":"Desk Lamp","amount":1599,"currency":"INR","status":"Shipped","order_date":"2026-11-25","return_window_days":7},
    {"order_id":"ORD1014","customer_id":"CUST1004","item":"USB Microphone","amount":3899,"currency":"INR","status":"Delivered","order_date":"2026-11-16","return_window_days":7},
    {"order_id":"ORD1015","customer_id":"CUST1005","item":"Wireless Charger","amount":1299,"currency":"INR","status":"Processing","order_date":"2026-11-26","return_window_days":7},
]
faqs = [
    {"faq_id":"FAQ01","question":"What is the return policy?","answer":"Eligible items can be returned within 7 days of delivery if unused and in original packaging."},
    {"faq_id":"FAQ02","question":"How long does shipping take?","answer":"Standard shipping usually takes 3–5 business days after dispatch."},
    {"faq_id":"FAQ03","question":"How do I track my order?","answer":"Share your order ID and support can look up the latest status."},
    {"faq_id":"FAQ04","question":"Can I cancel an order?","answer":"Orders can be cancelled before dispatch. Contact support if the cancel option is unavailable."},
    {"faq_id":"FAQ05","question":"When will I receive my refund?","answer":"Approved refunds are typically processed within 5–7 business days."},
    {"faq_id":"FAQ06","question":"What if my item arrived damaged?","answer":"Please stop using the item and share the order ID and a description. Support can create a ticket for review."},
    {"faq_id":"FAQ07","question":"Do you offer warranty?","answer":"Warranty coverage depends on the product. Check the product listing or provide the order ID to support."},
    {"faq_id":"FAQ08","question":"Can I change my delivery address?","answer":"Address changes may be possible before dispatch; contact support promptly."},
    {"faq_id":"FAQ09","question":"How can I contact a human agent?","answer":"Ask support to create a ticket and request a human follow-up."},
    {"faq_id":"FAQ10","question":"Are delivery fees refundable?","answer":"Delivery-fee refunds depend on the reason and the outcome of the support review."},
]
tickets = [
    {"ticket_id":"TCK9001","customer_id":"CUST1001","order_id":"ORD1001","issue":"Package arrived late","status":"Resolved","priority":"Normal"},
    {"ticket_id":"TCK9002","customer_id":"CUST1002","order_id":"ORD1003","issue":"Delivery date query","status":"Open","priority":"Low"},
    {"ticket_id":"TCK9003","customer_id":"CUST1004","order_id":"ORD1005","issue":"Keyboard key issue","status":"In progress","priority":"Normal"},
    {"ticket_id":"TCK9004","customer_id":"CUST1008","order_id":"ORD1009","issue":"Shipping update","status":"Open","priority":"Low"},
    {"ticket_id":"TCK9005","customer_id":"CUST1005","order_id":"ORD1006","issue":"Address correction request","status":"Open","priority":"High"},
]
for name, docs, key in [
    ("customers",customers,"customer_id"),("orders",orders,"order_id"),
    ("faqs",faqs,"faq_id"),("support_tickets",tickets,"ticket_id")
]:
    coll = db[name]
    coll.delete_many({})
    if docs:
        coll.insert_many(docs)
    coll.create_index(key, unique=True)
print("Seed complete. Collections: customers, orders, faqs, support_tickets")
client.close()
