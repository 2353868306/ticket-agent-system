"""Sample knowledge base — stores FAQ articles and resolved tickets for RAG retrieval."""

from models import KnowledgeArticle

FAQ_ARTICLES: list[KnowledgeArticle] = [
    KnowledgeArticle(
        id="FAQ-001",
        title="How to request a refund",
        content=(
            "Refunds are processed within 5-7 business days. "
            "To request a refund: (1) Go to Account > Billing > Refund, "
            "(2) Select the transaction, (3) Submit the request. "
            "If the transaction was more than 30 days ago, contact support."
        ),
        category="billing",
        keywords=["refund", "money back", "cancel order", "billing"],
    ),
    KnowledgeArticle(
        id="FAQ-002",
        title="Password reset instructions",
        content=(
            "To reset your password: (1) Click 'Forgot Password' on the login page, "
            "(2) Enter your registered email, (3) Check your inbox for a reset link "
            "(valid for 30 minutes). If you don't receive the email, check your spam folder."
        ),
        category="account",
        keywords=["password", "login", "forgot password", "can't sign in"],
    ),
    KnowledgeArticle(
        id="FAQ-003",
        title="Shipping times and tracking",
        content=(
            "Standard shipping takes 5-8 business days. Express shipping takes 2-3 business days. "
            "Tracking numbers are sent via email once the order ships. "
            "International orders may take 10-15 business days due to customs."
        ),
        category="shipping",
        keywords=["shipping", "delivery", "tracking", "when will I get"],
    ),
    KnowledgeArticle(
        id="FAQ-004",
        title="Cancel an order before it ships",
        content=(
            "Orders can be cancelled within 1 hour of placement. "
            "Go to Account > Orders > Cancel. "
            "If the 'Cancel' button is no longer available, the order has shipped "
            "and you may request a refund instead."
        ),
        category="orders",
        keywords=["cancel order", "change order", "modify order"],
    ),
    KnowledgeArticle(
        id="FAQ-005",
        title="Report a technical issue or bug",
        content=(
            "To report a technical issue: (1) Go to Help > Report a Problem, "
            "(2) Select the feature area, (3) Include steps to reproduce and screenshots. "
            "Our engineering team typically triages reported bugs within 24 hours."
        ),
        category="technical",
        keywords=["bug", "error", "not working", "crash", "technical issue"],
    ),
    KnowledgeArticle(
        id="FAQ-006",
        title="Payment methods accepted",
        content=(
            "We accept Visa, Mastercard, American Express, PayPal, and Apple Pay. "
            "All payments are processed securely through PCI-compliant partners. "
            "We do not store full credit card numbers on our servers."
        ),
        category="billing",
        keywords=["payment", "credit card", "pay", "charge"],
    ),
    KnowledgeArticle(
        id="FAQ-007",
        title="Account deletion request",
        content=(
            "To delete your account: (1) Go to Account > Settings > Privacy, "
            "(2) Click 'Delete Account', (3) Confirm your password. "
            "Account deletion is permanent and cannot be undone. "
            "Data is fully purged within 30 days."
        ),
        category="account",
        keywords=["delete account", "close account", "privacy", "GDPR"],
    ),
    KnowledgeArticle(
        id="FAQ-008",
        title="VIP customer support escalation",
        content=(
            "VIP tier customers have access to priority support with a dedicated agent. "
            "Average response time for VIP tickets is under 5 minutes. "
            "VIP hotline: 1-800-PRIORITY or email vip@example.com."
        ),
        category="account",
        keywords=["vip", "priority", "dedicated support", "premium"],
    ),
]

RESOLVED_TICKETS: list[dict] = [
    {
        "id": "RES-001",
        "title": "Overcharged on monthly subscription",
        "description": "Customer was charged $49.99 instead of the agreed $29.99 for the basic plan.",
        "resolution": "Issued a partial refund of $20.00. Updated billing plan to basic tier. Confirmed next charge will be correct.",
    },
    {
        "id": "RES-002",
        "title": "App crashes on startup after latest update",
        "description": "After updating to version 3.2.0, the app closes immediately on launch. Device is Android 12.",
        "resolution": "Identified as a known issue with Android 12 devices. Cleared cache and rolled back to 3.1.9. Engineering team notified.",
    },
    {
        "id": "RES-003",
        "title": "Package marked delivered but not received",
        "description": "Tracking shows delivered yesterday but customer never received the package.",
        "resolution": "Opened investigation with carrier. Issued a replacement order with express shipping at no charge.",
    },
    {
        "id": "RES-004",
        "title": "Cannot change email address",
        "description": "The email change field is greyed out in account settings. Customer recently changed it 3 days ago.",
        "resolution": "Explained the 7-day cooldown period for email changes due to security policy. Customer can update after the cooldown ends.",
    },
    {
        "id": "RES-005",
        "title": "Received wrong item in shipment",
        "description": "Ordered a blue medium t-shirt but received a red small hoodie instead.",
        "resolution": "Initiated return for the incorrect item. Shipped the correct item via express delivery. Provided prepaid return label.",
    },
]
