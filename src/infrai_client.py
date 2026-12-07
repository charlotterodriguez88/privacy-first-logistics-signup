import json
import os
import time
import uuid
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(Exception):
    def __init__(self, code, detail, status):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class _Session:
    def __init__(self, client):
        self.client = client

    def create(self, user_id, method="password", mfa_factor=None, require_mfa=False):
        payload = {"user_id": user_id, "method": method, "mfa_factor": mfa_factor, "require_mfa": require_mfa}
        return self.client.request("POST", "/v1/auth/session/create", payload, f"session:{user_id}")

    def revoke(self, session_id):
        return self.client.request("POST", "/v1/auth/session/revoke/{0}".format(session_id), {},
                                   f"revoke-session:{session_id}")


class _User:
    def __init__(self, client):
        self.client = client

    def create(self, email, password, name, metadata, vendor="password", mode="default_vendor", idempotency_key=None):
        payload = {"email": email, "password": password, "name": name, "metadata": metadata,
                   "vendor": vendor, "mode": mode, "idempotency_key": idempotency_key or str(uuid.uuid4())}
        return self.client.request("POST", "/v1/auth/user/create", payload, payload["idempotency_key"])

    def delete(self, user_id):
        return self.client.request("DELETE", "/v1/auth/user/delete/{0}".format(user_id), {},
                                   f"delete-user:{user_id}")


class _Auth:
    def __init__(self, client):
        self.user = _User(client)
        self.session = _Session(client)


class Infrai:
    def __init__(self, key=None, base_url="https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.auth = _Auth(self)

    def request(self, method, path, payload, idempotency_key):
        body = json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                   "Idempotency-Key": idempotency_key}
        for attempt in range(4):
            try:
                request = Request(self.base_url + path, data=body, headers=headers, method=method)
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
            except HTTPError as exc:
                status = exc.code
                raw = exc.read().decode("utf-8")
                if status == 429 and attempt < 3:
                    retry_after = exc.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2 ** attempt)
                    continue
            except URLError:
                raise
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope.get("data")
        raise RuntimeError("request retry budget exhausted")

    def send_welcome(self, recipient, name, shipment_count):
        return self.request("POST", "/v1/email/send", {
            "to": recipient,
            "subject": "Your logistics account is ready",
            "body": f"Hello {name}. You can now track {shipment_count} shipment(s).",
        }, f"welcome:{recipient}:{uuid.uuid4()}")


infrai = Infrai()
