"""MCP server exposing support-ticket operations over stdio."""
from mcp.server.fastmcp import FastMCP
from src.db import get_db
from datetime import datetime, timezone
import uuid

mcp = FastMCP("customer-support-tools")

@mcp.tool()
def create_support_ticket(customer_id: str, issue: str, order_id: str = "", priority: str = "Normal") -> dict:
    """Create a support ticket. Only call after the customer explicitly confirms creation."""
    db = get_db()
    customer = db.customers.find_one({"customer_id": customer_id})
    if not customer:
        return {"error": "Customer ID not found; ticket was not created."}
    if order_id and not db.orders.find_one({"order_id": order_id, "customer_id": customer_id}):
        return {"error": "Order does not belong to this customer; ticket was not created."}
    ticket_id = "TCK-" + uuid.uuid4().hex[:8].upper()
    record = {
        "ticket_id": ticket_id, "customer_id": customer_id, "order_id": order_id,
        "issue": issue, "priority": priority, "status": "Open",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    db.support_tickets.insert_one(record)
    record.pop("_id", None)
    return record

@mcp.tool()
def get_support_ticket(ticket_id: str) -> dict:
    """Retrieve a support ticket using its ticket ID."""
    doc = get_db().support_tickets.find_one({"ticket_id": ticket_id}, {"_id": 0})
    return doc or {"error": "Ticket not found."}

@mcp.tool()
def calculate_refund_estimate(order_id: str) -> dict:
    """Estimate the maximum item refund amount from an order record; this is not an approval."""
    order = get_db().orders.find_one({"order_id": order_id}, {"_id": 0})
    if not order:
        return {"error": "Order not found."}
    return {
        "order_id": order_id, "estimated_item_refund": order["amount"],
        "currency": order.get("currency", "INR"),
        "note": "Estimate only. A human support review determines refund eligibility."
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")
