"""
generate_data.py
Generates a realistic synthetic Amazon Seller Complaint dataset (1,000+ rows).
Run: python python/generate_data.py
"""

import random
import csv
import os
from datetime import datetime, timedelta

random.seed(42)

# ── Constants ──────────────────────────────────────────────────────────────────
CATEGORIES = {
    "Account Health": {
        "subs": ["Policy Violation", "Account Suspension", "Review Manipulation", "IP Complaint"],
        "sla_hrs": 48,
        "escalation_base": 0.35,
    },
    "Payments": {
        "subs": ["Disbursement Delay", "Reserve Hold", "Incorrect Charge", "Missing Payment"],
        "sla_hrs": 24,
        "escalation_base": 0.25,
    },
    "Listings": {
        "subs": ["ASIN Suppressed", "Buy Box Lost", "Listing Removed", "Content Error"],
        "sla_hrs": 24,
        "escalation_base": 0.20,
    },
    "FBA": {
        "subs": ["Lost Inventory", "Damaged Inventory", "Stranded Inventory", "Reimbursement Delay"],
        "sla_hrs": 72,
        "escalation_base": 0.30,
    },
    "Returns": {
        "subs": ["False Return Claim", "Returnless Refund", "Return Policy Abuse", "Item Not Received"],
        "sla_hrs": 48,
        "escalation_base": 0.22,
    },
    "Suspensions": {
        "subs": ["Inauthentic Complaint", "Safety Issue", "ASIN Restriction", "Performance Threshold"],
        "sla_hrs": 72,
        "escalation_base": 0.50,
    },
    "A-to-Z Claims": {
        "subs": ["Item Not Received", "Item Not As Described", "Late Delivery", "Buyer Fraud"],
        "sla_hrs": 48,
        "escalation_base": 0.40,
    },
}

PRIORITIES = ["Low", "Medium", "High", "Critical"]
REGIONS = ["NA", "EU", "FE", "IN"]
MARKETPLACES = {
    "NA": ["amazon.com", "amazon.ca", "amazon.com.mx"],
    "EU": ["amazon.co.uk", "amazon.de", "amazon.fr", "amazon.it"],
    "FE": ["amazon.co.jp", "amazon.com.au"],
    "IN": ["amazon.in"],
}
AGENTS = [
    "Priya Sharma", "James Okafor", "Maria Lopez", "Wei Zhang",
    "Fatima Al-Hassan", "Carlos Rivera", "Aisha Patel", "David Kim",
    "Nadia Petrov", "Samuel Adeyemi",
]
ESCALATION_REASONS = [
    "Seller threatened legal action",
    "Repeat complaint (3rd time)",
    "High-value account ($100k+ sales)",
    "Media / PR risk",
    "Policy ambiguity",
    "System error confirmed",
    "SLA severely breached",
    "Regulatory requirement",
]

COMPLAINT_TEMPLATES = {
    "Account Health": [
        "My account health dashboard shows a policy warning for {sub} but I have not violated any policies. I need immediate review.",
        "I received an email about {sub} on my account. This is incorrect and is affecting my business severely.",
        "Amazon flagged my account for {sub} without proper justification. My account has been in good standing for {years} years.",
    ],
    "Payments": [
        "My {sub} has been delayed for over {days} days. I urgently need this resolved as it is impacting my cash flow.",
        "There is an issue with {sub} on my seller account. The amount of ${amount} has not been credited.",
        "I have been experiencing {sub} for the past {days} business days. Please escalate this immediately.",
    ],
    "Listings": [
        "My ASIN {asin} has been affected by {sub}. This is causing significant revenue loss of approximately ${amount} per day.",
        "My product listing experienced {sub} without any notification. Please review ASIN {asin} urgently.",
        "I am unable to sell due to {sub}. This has been ongoing for {days} days with no resolution.",
    ],
    "FBA": [
        "Amazon FBA has {sub} for shipment ID {ship_id}. The total value is approximately ${amount}.",
        "I am filing a claim for {sub} at an Amazon fulfillment center. Units missing: {units}.",
        "My FBA inventory shows {sub}. I submitted a case {days} days ago and still have no resolution.",
    ],
    "Returns": [
        "A buyer submitted a {sub} claim on order {order_id}. The item was delivered and in perfect condition.",
        "I am disputing a {sub} for order {order_id}. This appears to be fraudulent behavior by the buyer.",
        "The {sub} for order {order_id} was approved without my consent. I am requesting a review.",
    ],
    "Suspensions": [
        "My selling privileges were suspended due to {sub}. I am a legitimate seller with {years} years on the platform.",
        "I received a suspension notice for {sub}. I have submitted my Plan of Action {days} days ago with no response.",
        "My account was suspended for {sub} which is an error. I need immediate reinstatement as I have active orders.",
    ],
    "A-to-Z Claims": [
        "A buyer opened an A-to-Z claim for {sub} on order {order_id}. Tracking shows the item was delivered.",
        "I am appealing an A-to-Z claim decision for order {order_id}. The claim was for {sub} which is false.",
        "Order {order_id} has an A-to-Z claim for {sub}. I have all proof of delivery and need this overturned.",
    ],
}


def random_date(start, end):
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def generate_complaint_text(category, sub):
    template = random.choice(COMPLAINT_TEMPLATES[category])
    return template.format(
        sub=sub,
        days=random.randint(3, 30),
        years=random.randint(1, 10),
        amount=random.randint(100, 50000),
        asin="B0" + "".join([str(random.randint(0, 9)) for _ in range(8)]),
        ship_id="FBA" + str(random.randint(100000, 999999)),
        order_id="114-" + str(random.randint(1000000, 9999999)) + "-" + str(random.randint(1000000, 9999999)),
        units=random.randint(5, 500),
    )


def generate_row(ticket_id, start_date, end_date):
    category = random.choices(
        list(CATEGORIES.keys()),
        weights=[15, 18, 20, 12, 13, 10, 12],
        k=1
    )[0]
    cat_data = CATEGORIES[category]
    sub = random.choice(cat_data["subs"])
    priority = random.choices(PRIORITIES, weights=[30, 40, 20, 10], k=1)[0]
    region = random.choice(REGIONS)
    marketplace = random.choice(MARKETPLACES[region])
    agent = random.choice(AGENTS)

    complaint_date = random_date(start_date, end_date)
    sla_target = cat_data["sla_hrs"]

    # Response and resolution times
    priority_multiplier = {"Low": 1.5, "Medium": 1.0, "High": 0.7, "Critical": 0.4}[priority]
    first_response_hrs = round(random.uniform(0.5, sla_target * 0.4) * priority_multiplier, 1)
    resolution_hrs = round(first_response_hrs + random.uniform(2, sla_target * 1.8), 1)

    sla_breached = resolution_hrs > sla_target

    # Escalation logic
    esc_prob = cat_data["escalation_base"]
    if priority in ["High", "Critical"]:
        esc_prob += 0.20
    if sla_breached:
        esc_prob += 0.15
    escalated = random.random() < min(esc_prob, 0.90)
    escalation_reason = random.choice(ESCALATION_REASONS) if escalated else ""

    # Refund logic
    refund_categories = {"Payments", "FBA", "Returns", "A-to-Z Claims"}
    refund_prob = 0.60 if category in refund_categories else 0.15
    refund_issued = random.random() < refund_prob
    refund_amount = round(random.uniform(10, 5000), 2) if refund_issued else 0.0

    # Satisfaction score — lower if escalated or SLA breached
    base_sat = 3.5
    if escalated:
        base_sat -= 1.2
    if sla_breached:
        base_sat -= 0.8
    if priority == "Critical":
        base_sat -= 0.5
    satisfaction = max(1, min(5, round(base_sat + random.uniform(-0.5, 1.0))))

    resolution_status = "Escalated" if escalated else ("Resolved" if random.random() < 0.85 else "Pending")

    return {
        "ticket_id": f"TKT-{ticket_id:05d}",
        "seller_id": f"SELLER-{random.randint(1000, 9999)}",
        "complaint_date": complaint_date.strftime("%Y-%m-%d"),
        "category": category,
        "sub_category": sub,
        "complaint_text": generate_complaint_text(category, sub),
        "priority": priority,
        "assigned_agent": agent,
        "first_response_hrs": first_response_hrs,
        "resolution_hrs": resolution_hrs,
        "sla_target_hrs": sla_target,
        "sla_breached": int(sla_breached),
        "escalated": int(escalated),
        "escalation_reason": escalation_reason,
        "refund_issued": int(refund_issued),
        "refund_amount": refund_amount,
        "resolution_status": resolution_status,
        "seller_satisfaction_score": satisfaction,
        "region": region,
        "marketplace": marketplace,
    }


def main():
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2025, 12, 31)
    rows = [generate_row(i, start_date, end_date) for i in range(1, 1201)]

    out_path = os.path.join(os.path.dirname(__file__), "..", "data", "seller_complaints_raw.csv")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    fieldnames = list(rows[0].keys())
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Generated {len(rows)} complaint records → {out_path}")


if __name__ == "__main__":
    main()
