from dataclasses import dataclass, field

from .infrai_client import Infrai


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    kind: str
    occurred_at: str
    note: str = ""


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    object_name: str
    sha256: str


@dataclass(frozen=True)
class ShipmentException:
    shipment_id: str
    code: str
    detail: str
    resolved: bool = False


@dataclass
class SignupLedger:
    welcomed: set[str] = field(default_factory=set)


def register_dispatcher(infrai: Infrai, email: str, password: str, name: str,
                       shipment_count: int, ledger: SignupLedger | None = None):
    ledger = ledger or SignupLedger()
    user = infrai.auth.user.create(email, password, name, {"role": "dispatcher", "privacy": "minimal"})
    user_id = user["user_id"]
    session = None
    try:
        session = infrai.auth.session.create(user_id, method="password", require_mfa=False)
        if email not in ledger.welcomed:
            mail = infrai.send_welcome(email, name, shipment_count)
            ledger.welcomed.add(email)
        else:
            mail = {"message_id": "already-sent"}
        return {"user_id": user_id, "session": session, "message_id": mail["message_id"]}
    except Exception:
        if session and session.get("id"):
            infrai.auth.session.revoke(session["id"])
        infrai.auth.user.delete(user_id)
        raise


def should_alert(event: ShipmentEvent, exception: ShipmentException) -> bool:
    return event.kind == "delayed" and exception.shipment_id == event.shipment_id and not exception.resolved
