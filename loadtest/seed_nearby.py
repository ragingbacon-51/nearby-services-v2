"""Seed a realistic data set for load testing. Never run against real data.

    docker compose exec web python manage.py shell -c "exec(open('loadtest/seed_nearby.py').read())"

Size is controlled with LT_USERS (default 100000; 20% providers). Writes loadtest/tokens.json
for the k6 scripts.
"""

import binascii
import json
import os
import random
import time
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db import connection
from django.utils import timezone
from rest_framework.authtoken.models import Token

from marketplace.models import (
    Booking,
    BookingMessage,
    Category,
    InAppNotification,
    Offering,
    Profile,
    Review,
)

User = get_user_model()
rng = random.Random(42)
started = time.time()
TOTAL = int(os.environ.get("LT_USERS", "100000"))
PROVIDERS = TOTAL // 5
CUSTOMERS = TOTAL - PROVIDERS
TOKEN_CUSTOMERS = int(os.environ.get("LT_TOKEN_CUSTOMERS", "5000"))
TOKEN_PROVIDERS = int(os.environ.get("LT_TOKEN_PROVIDERS", "1000"))
CENTER = (-1.286389, 36.817223)  # Nairobi
BATCH = 5000


def log(message):
    print(f"[{time.time() - started:6.1f}s] {message}", flush=True)


if User.objects.filter(username="lt_c0").exists():
    raise SystemExit("Seed data already present; recreate the database to reseed.")

password_hash = make_password("load-test-only-password")  # hashed once, not per user
now = timezone.now()

users = User.objects.bulk_create(
    [User(username=f"lt_p{i}", password=password_hash) for i in range(PROVIDERS)]
    + [User(username=f"lt_c{i}", password=password_hash) for i in range(CUSTOMERS)],
    batch_size=BATCH,
)
provider_users, customer_users = users[:PROVIDERS], users[PROVIDERS:]
log(f"users: {len(users)}")

profiles = []
for index, user in enumerate(provider_users):
    profiles.append(
        Profile(
            user=user,
            role="provider",
            phone=f"+2547{index % 100000000:08d}",
            phone_verified=True,
            identity_status="approved",
            description="Load test provider",
            # Dense city spread, roughly 45 x 45 km around the centre.
            latitude=CENTER[0] + rng.uniform(-0.2, 0.2),
            longitude=CENTER[1] + rng.uniform(-0.2, 0.2),
        )
    )
for index, user in enumerate(customer_users):
    profiles.append(
        Profile(
            user=user,
            role="customer",
            phone=f"+2547{index % 100000000:08d}",
            phone_verified=True,
        )
    )
Profile.objects.bulk_create(profiles, batch_size=BATCH)
provider_profiles = list(Profile.objects.filter(role="provider").order_by("id"))
log(f"profiles: {len(profiles)}")

categories = list(Category.objects.filter(active=True))
offerings = []
for profile in provider_profiles:
    for category in rng.sample(categories, k=rng.choice((1, 1, 2))):
        fixed = rng.random() < 0.6
        offerings.append(
            Offering(
                provider=profile,
                category=category,
                pricing="fixed" if fixed else "quote",
                price_kes=rng.randrange(500, 5000, 50) if fixed else None,
                profession_verified=True,
                active=True,
            )
        )
Offering.objects.bulk_create(offerings, batch_size=BATCH)
offerings = list(Offering.objects.all())
log(f"offerings: {len(offerings)} across {len(categories)} categories")

statuses = ["pending", "quoted", "confirmed", "completed", "payment_due", "declined"]
bookings = []
for index in range(TOTAL * 2):
    offering = offerings[rng.randrange(len(offerings))]
    bookings.append(
        Booking(
            customer=customer_users[index % len(customer_users)],
            offering=offering,
            pricing=offering.pricing,
            price_kes=offering.price_kes,
            details="Load test booking",
            address="Nairobi",
            scheduled_for=now + timedelta(days=rng.randrange(1, 30)),
            status=rng.choice(statuses),
        )
    )
Booking.objects.bulk_create(bookings, batch_size=BATCH)
bookings = list(
    Booking.objects.values_list("id", "customer_id", "status", "offering__provider__user_id")
)
log(f"bookings: {len(bookings)}")

messages, notifications, reviews = [], [], []
for booking_id, customer_id, status, provider_user_id in bookings:
    for n in range(rng.choice((0, 0, 1, 3, 6))):
        sender = customer_id if n % 2 == 0 else provider_user_id
        messages.append(BookingMessage(booking_id=booking_id, sender_id=sender, body=f"m{n}"))
    notifications.append(
        InAppNotification(
            recipient_id=customer_id,
            booking_id=booking_id,
            kind="booking",
            message="Booking update.",
        )
    )
    if status == "completed" and rng.random() < 0.5:
        reviews.append(Review(booking_id=booking_id, rating=rng.randint(1, 5), comment="ok"))
BookingMessage.objects.bulk_create(messages, batch_size=BATCH)
InAppNotification.objects.bulk_create(notifications, batch_size=BATCH)
Review.objects.bulk_create(reviews, batch_size=BATCH)
log(f"messages: {len(messages)} notifications: {len(notifications)} reviews: {len(reviews)}")

token_customers = customer_users[:TOKEN_CUSTOMERS]
kinds = {u.id: "customer" for u in token_customers}
kinds.update({u.id: "provider" for u in provider_users[:TOKEN_PROVIDERS]})
keys = {uid: binascii.hexlify(os.urandom(20)).decode() for uid in kinds}
Token.objects.bulk_create([Token(key=k, user_id=uid) for uid, k in keys.items()], batch_size=BATCH)

with connection.cursor() as cursor:
    cursor.execute(
        "SELECT DISTINCT ON (customer_id) customer_id, id FROM marketplace_booking "
        "WHERE customer_id = ANY(%s) ORDER BY customer_id, id",
        [[u.id for u in token_customers]],
    )
    first_booking = dict(cursor.fetchall())

with open("loadtest/tokens.json", "w") as handle:
    json.dump(
        {
            "tokens": [
                {"token": keys[uid], "kind": kind, "booking_id": first_booking.get(uid)}
                for uid, kind in kinds.items()
            ],
            "bookable": [
                {
                    "id": o.id,
                    "pricing": o.pricing,
                    "price": str(o.price_kes) if o.price_kes else None,
                }
                for o in rng.sample(offerings, k=min(2000, len(offerings)))
            ],
            "category_ids": [c.id for c in categories],
            "offering_ids": [o.id for o in rng.sample(offerings, k=min(5000, len(offerings)))],
            "center": CENTER,
        },
        handle,
    )
with connection.cursor() as cursor:
    cursor.execute("ANALYZE")
log("done; wrote loadtest/tokens.json")
