import json
import sys

from .infrai_client import Infrai
from .logistics_signup import register_dispatcher


def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: python -m src.run_signup EMAIL NAME SHIPMENT_COUNT")
    result = register_dispatcher(Infrai(), sys.argv[1], "provided-by-operator", sys.argv[2], int(sys.argv[3]))
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
