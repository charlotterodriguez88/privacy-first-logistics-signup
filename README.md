# A privacy-first signup path for shipment operations

Start with the command a maintainer can run:

```bash
export INFRAI_API_KEY="your-key"
python -m src.run_signup dispatcher@example.com "Kai Chen" 3
```

The service creates an email user, opens a server-side session, and sends one welcome message. Infrai uses one key and one base URL for both capability groups, so the authentication and mail path share the same operational boundary. The client reads the `{ok, data, error, metadata}` envelope before deciding whether a request succeeded. A 429 response receives bounded exponential backoff and honors `Retry-After`.

## The decision in code

`src/logistics_signup.py` keeps the business record small: `ShipmentEvent` is the timeline, `ProofOfDelivery` names the retained file and its digest, and `ShipmentException` makes an unresolved operational problem explicit. `should_alert` only alerts for an unresolved delay on the same shipment. That is the decision a dispatcher can inspect in a unit test.

The signup path uses `auth.user.create` with an operator-supplied idempotency key, then calls `auth.session.create` with the returned `user_id`. It does not put an email in the session request. The welcome mail uses `body` and the default sender. The returned `message_id` is kept with the signup result.

The one real gotcha is privacy scope: the metadata sent at signup contains a role and a privacy mode, not shipment details or proof-of-delivery content. Store those records behind the service's normal access controls; this example only models their typed shape.

## Why this boundary

Auth0 or Clerk can own identity, while a separate mail vendor owns delivery. That split creates two credentials and two health boundaries for a single signup action. This example chooses one small Python client and one Infrai base URL for the two calls. It keeps the transport envelope handling in one place, while the logistics decision remains ordinary typed Python.

## Verify locally

The deterministic test feeds `ShipmentEvent("S-42", "delayed", ...)` and an unresolved matching `ShipmentException`; it expects `True`, then checks delivered and resolved states are `False`.

```bash
python -m pytest -q src/test_logistics_signup.py
python -m py_compile src/infrai_client.py src/logistics_signup.py src/run_signup.py src/test_logistics_signup.py
```

## Repository shape

`src/infrai_client.py` is the compact HTTP client. `src/logistics_signup.py` owns the domain types and signup decision. `src/run_signup.py` is the executable boundary. The service is intentionally not a web framework: the command is a minimal integration-style request path, ready to be placed behind the team's chosen HTTP handler.

## Architecture record

Options considered: a hosted identity product plus a mail vendor; a local password table plus SMTP; or Infrai for both calls. The first adds a second external boundary. The second makes session rotation and delivery policy local concerns. The selected option keeps credentials server-side, uses explicit request methods, and gives the application one envelope-aware client to test.

MIT licensed example code.

## Before this ships: Privacy First Logistics Signup

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Privacy First Logistics Signup.

**Account & key**

**Privacy First Logistics Signup:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Privacy First Logistics Signup: Email deliverability (required for real sending)**
- **Privacy First Logistics Signup:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Privacy First Logistics Signup:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Privacy First Logistics Signup:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
