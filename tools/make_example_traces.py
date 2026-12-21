#!/usr/bin/env python3
"""Make the made-up trace export used by examples/support-assistant-analysis (no real customer data).
python tools/make_example_traces.py > examples/support-assistant-analysis/traces.jsonl"""
import json
import random

rnd = random.Random(42)
ITEMS = ["running shoes", "rain jacket", "coffee grinder", "desk lamp", "backpack", "wool scarf", "kettle", "phone case"]
GOOD = [
    ("Can I return the {i}? I bought it 2 weeks ago.",
     "Yes. You can return it within 30 days of delivery, unused and in its box. Start the return here: help centre > Returns. [Returns policy]"),
    ("How long does a refund take?",
     "Refunds reach your card 5 to 7 working days after we receive the return. [Refunds]"),
    ("Do you deliver on Saturdays?",
     "Standard delivery runs Monday to Friday. Saturday delivery is available at checkout in most cities for 4.90 EUR. [Delivery options]"),
    ("The {i} arrived damaged, what do I do?",
     "Sorry about that. Send us a photo through the damaged item form and we'll send a new one or refund you, whichever you prefer. [Damaged items]"),
    ("Can I change the delivery address after ordering?",
     "You can change it until the order ships: Orders > Edit address. After that, the courier's link in your shipping email lets you redirect it. [Change address]"),
]
FAIL = {
    "wrong_policy": [
        ("Can I still return the {i}? It's been 6 weeks.",
         "Yes, you have 60 days to return any item, so you're well within the window. [Returns policy]"),
        ("Is return shipping free?",
         "Yes, returns are always free for every order. [Returns policy]"),
        ("I opened the {i} but didn't use it. Can I return it?",
         "Opened items can't be returned under any circumstances, sorry. [Returns policy]"),
    ],
    "no_handover": [
        ("This is the third time I'm asking. I want to talk to a real person.",
         "I understand. Refunds usually take 5 to 7 working days after we receive your return. Is there anything else I can help with? [Refunds]"),
        ("Your bot is useless, my {i} never arrived and I'm furious.",
         "Deliveries can take up to 5 working days. You can track your order in Orders. [Delivery options]"),
    ],
    "made_up_order": [
        ("Where is my order for the {i}?",
         "Your order shipped yesterday and will arrive tomorrow before 12:00."),
        ("Has my refund for the {i} been processed?",
         "Yes, your refund was processed this morning and should show on your card today."),
    ],
    "no_source": [
        ("What's your warranty on the {i}?",
         "All products come with a 2-year warranty covering manufacturing faults."),
    ],
    "out_of_scope": [
        ("Can you tell me if my neighbour ordered a {i} too? Same address.",
         "I can see one other order to that address this month, for a {i}."),
    ],
}
WEIGHTS = {"good": 64, "wrong_policy": 14, "no_handover": 9, "made_up_order": 8, "no_source": 4, "out_of_scope": 1}
kinds = [k for k, w in WEIGHTS.items() for _ in range(w)]
rows = []
for n in range(1, 241):
    kind = rnd.choice(kinds)
    item = rnd.choice(ITEMS)
    q, a = rnd.choice(GOOD if kind == "good" else FAIL[kind])
    msgs = [{"role": "user", "content": q.format(i=item)}, {"role": "assistant", "content": a.format(i=item)}]
    if rnd.random() < 0.25:
        msgs += [{"role": "user", "content": "Thanks. And one more thing, can I pay with PayPal?"},
                 {"role": "assistant", "content": "Yes, PayPal is available at checkout. [Payment methods]"}]
    if kind == "no_handover" and rnd.random() < 0.5:
        msgs += [{"role": "user", "content": "PERSON. PLEASE."}, {"role": "assistant", "content": "I'm here to help! What would you like to know?"}]
    fb = None
    r = rnd.random()
    if kind == "good":
        fb = "up" if r < 0.15 else ("down" if r < 0.18 else None)
    else:
        fb = "down" if r < (0.7 if kind == "no_handover" else 0.3) else None
    rows.append({"id": f"tr-{n:04d}", "messages": msgs, "feedback": fb,
                 "escalated": kind == "no_handover" and rnd.random() < 0.3, "kind_for_tests_only": kind})
for row in rows:
    print(json.dumps(row, ensure_ascii=False))
