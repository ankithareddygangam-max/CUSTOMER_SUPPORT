from langchain_core.tools import tool
from src.db import get_db

@tool
def search_customer(customer_id: str) -> dict:
    """Find a customer profile using their customer ID, for example CUST1001."""
    doc = get_db().customers.find_one({"customer_id": customer_id}, {"_id": 0})
    return doc or {"error": f"No customer found for {customer_id}"}

@tool
def get_order_status(order_id: str) -> dict:
    """Look up the current status and details of an order by order ID, for example ORD1001."""
    doc = get_db().orders.find_one({"order_id": order_id}, {"_id": 0})
    return doc or {"error": f"No order found for {order_id}"}

@tool
def search_faq(question: str) -> list:
    """Search support FAQs for an answer to a customer's question."""
    docs = list(get_db().faqs.find({}, {"_id": 0}))
    words = set(question.lower().split())
    ranked = sorted(docs, key=lambda d: sum(w in (d["question"]+" "+d["answer"]).lower() for w in words), reverse=True)
    return ranked[:3]

@tool
def get_customer_tickets(customer_id: str) -> list:
    """List support tickets belonging to a customer ID."""
    return list(get_db().support_tickets.find({"customer_id": customer_id}, {"_id": 0}).sort("_id", -1).limit(10))

def all_db_tools():
    return [search_customer, get_order_status, search_faq, get_customer_tickets]
