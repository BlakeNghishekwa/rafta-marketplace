"""Text for the information and legal pages.

Each page is a title plus a list of (heading, paragraphs) sections.
Legal pages are DRAFTS built from the decisions made so far. Have them
reviewed before launch. {placeholders} are filled from Rafta settings.
"""

DRAFT = "Draft for review before launch. Not legal advice."

PAGES = {
    "how-it-works": {
        "title": "How it works",
        "sections": [
            ("Buying", [
                "Every item is inspected, cleaned and photographed by the Rafta team, and has an item number such as RF-0001.",
                "Pay cash at the warehouse, or pay by bank deposit or wallet using the item number as your reference. Bring your proof of payment to collect, or upload it on the item page.",
                "Items are not reserved. The first buyer with a confirmed payment to collect gets the item. If it has already gone, you get a full refund.",
                "Want delivery? Upload your proof and choose delivery. We confirm the fee, which depends on distance and vehicle size, then dispatch.",
            ]),
            ("Selling", [
                "Bring your item to the warehouse, or request a collection and send us photos.",
                "We inspect it, check the market and agree a price with you in person. We either buy it outright (when we have cash available) or sell it for you on consignment.",
                "Track your item online from Received to Paid out. If it hasn't sold after 2 months, we call you to agree a lower price.",
            ]),
            ("Find it for me", [
                "Upload a photo of what you are looking for. Shops that stock that category reply with a price.",
                "Accept one offer and you get a Rafta code. Show it at the shop to get the quoted price. You pay the shop directly.",
            ]),
        ],
    },
    "help": {
        "title": "Help and FAQ",
        "sections": [
            ("Do I need an account to buy?", ["No. You only need your name and phone number. An account lets you see your purchases and track items you sell."]),
            ("What if two people pay for the same item?", ["The first confirmed buyer to collect gets it. Anyone else who paid gets a full refund."]),
            ("Can I return an item?", ["Second hand items are sold as inspected and cannot be returned. New items carry a warranty."]),
            ("How long do I have to collect?", ["{collection_days} days from your payment."]),
            ("How do I pay?", ["Cash at the warehouse, a bank deposit, or a wallet payment (eWallet, EasyWallet or PayToday). Always use the item number as your reference."]),
            ("When do sellers get paid?", ["Items bought outright are paid on the spot. Consignment items are paid after the buyer collects. Your share shows in your Rafta wallet."]),
        ],
    },
    "contact": {
        "title": "Contact Rafta",
        "sections": [
            ("Warehouse", ["{warehouse_address}", "Open: {opening_hours}"]),
            ("Call or WhatsApp", ["{phone}"]),
        ],
    },
    "about": {
        "title": "About Rafta",
        "sections": [("Why Rafta", ["[YOUR STORY]"])],
    },
    "terms": {
        "title": "Terms and conditions",
        "draft": True,
        "sections": [
            ("Who we are", ["Rafta is operated by [REGISTERED BUSINESS NAME], registered in Namibia under number [NUMBER]."]),
            ("Buying from Rafta", [
                "Listings are not reservations. An item belongs to the first buyer whose payment is confirmed and who collects it, or to whom it is dispatched.",
                "Prices are in Namibian dollars. Delivery fees are confirmed before dispatch.",
            ]),
            ("Using Find it for me", [
                "Shop prices are set by the shops and are only valid with a Rafta code before its expiry date. Sales happen between you and the shop.",
            ]),
            ("Accounts", ["Keep your password private. We may close accounts that misuse Rafta."]),
        ],
    },
    "privacy": {
        "title": "Privacy policy",
        "draft": True,
        "sections": [
            ("What we collect", ["Your name, phone number, delivery address, photos you upload and proofs of payment."]),
            ("Why", ["To process sales, arrange collections and deliveries, pay sellers and pass Find it for me requests to shops. Shops see your photo, description and town, not your phone number."]),
            ("Your choices", ["Contact us to see, correct or delete your information."]),
        ],
    },
    "refunds": {
        "title": "Refund policy",
        "draft": True,
        "sections": [
            ("Item already gone", ["If you paid for an item that another buyer collected first, you get a full refund to the account or wallet you paid from."]),
            ("Returns", ["Second hand items are sold as inspected and are not refundable. New items carry the manufacturer's or Rafta's warranty: [WARRANTY TERMS]."]),
            ("Uncollected items", ["Items not collected within {collection_days} days of payment: [POLICY TO CONFIRM]."]),
        ],
    },
    "delivery": {
        "title": "Delivery policy",
        "draft": True,
        "sections": [
            ("Fees", ["Delivery fees depend on distance and on whether the item needs a small car or a truck. We confirm the fee before dispatch."]),
            ("Areas", ["[AREAS COVERED]"]),
            ("Payment", ["Delivery is only arranged after your payment is confirmed in Rafta's account."]),
        ],
    },
    "consignment": {
        "title": "Consignment terms",
        "draft": True,
        "sections": [
            ("The agreement", ["You keep ownership of a consigned item until it sells. Rafta stores, cleans, photographs and lists it at the price agreed with you."]),
            ("Price reviews", ["If an item hasn't sold after 2 months, Rafta contacts you to agree a lower price or for you to collect it."]),
            ("Payment", ["After the buyer collects, your share (sale price minus Rafta's fee and any collection fee you chose to have deducted) is added to your Rafta wallet and paid out by Rafta."]),
            ("Collection fee", ["If Rafta collects your item, you choose to pay the fee upfront or have it deducted from the sale."]),
        ],
    },
    "shop-terms": {
        "title": "Shop subscription terms",
        "draft": True,
        "sections": [
            ("Subscription", ["Shops pay a monthly subscription to receive Find it for me requests. Plans: [TO BE CONFIRMED]."]),
            ("Offers", ["Shops must honour the price quoted to a buyer who shows a valid, unused Rafta code before its expiry date."]),
            ("Codes", ["Redeem every code through the dashboard. Each code can be used once."]),
        ],
    },
    "prohibited": {
        "title": "Prohibited items",
        "draft": True,
        "sections": [
            ("We do not accept", ["Stolen goods, weapons and ammunition, drugs and medicines, alcohol and tobacco, counterfeit goods, live animals, and anything illegal to sell in Namibia. [REVIEW LIST]"]),
            ("Proof of ownership", ["We may ask for proof of ownership, especially for phones, laptops and vehicle parts."]),
        ],
    },
}
