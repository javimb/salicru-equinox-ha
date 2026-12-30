#!/usr/bin/env python3
"""Manual smoke test for the Salicru EQUINOX cloud client.

Runs a real NextAuth login and a data fetch against the live cloud API, using
credentials supplied via environment variables. Prints a small, sanitised
summary — never the password, the ``raw-token``, or full response bodies (the
payloads contain PII such as the owner email and address).

Usage (from the repo root):

  SALICRU_EMAIL=you@example.com \
  SALICRU_PASSWORD='...' \
  SALICRU_PLANT_ID=123 \
  .venv/bin/python scripts/smoke_test.py

The Plant ID is the number in the web URL:
  https://equinox.salicru.com/plant/<plant_id>/measures

Exit codes: 0 success, 1 API error (auth / connection / plant), 2 usage error.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Make the repo root importable so `custom_components` resolves no matter the CWD.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from custom_components.salicru_equinox.api import (  # noqa: E402
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruEquinoxApiClient,
    SalicruPlantError,
)

USAGE = (
    "usage: SALICRU_EMAIL=... SALICRU_PASSWORD=... SALICRU_PLANT_ID=<id> "
    "python scripts/smoke_test.py"
)


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"error: missing environment variable {name}\n{USAGE}", file=sys.stderr)
        raise SystemExit(2)
    return value


def _plant_id() -> int:
    raw = _required_env("SALICRU_PLANT_ID")
    try:
        plant_id = int(raw)
    except ValueError:
        print(
            f"error: SALICRU_PLANT_ID must be a positive integer, got {raw!r}",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if plant_id <= 0:
        print(f"error: SALICRU_PLANT_ID must be positive, got {plant_id}", file=sys.stderr)
        raise SystemExit(2)
    return plant_id


async def _run() -> None:
    email = _required_env("SALICRU_EMAIL")
    password = _required_env("SALICRU_PASSWORD")
    plant_id = _plant_id()

    client = SalicruEquinoxApiClient(email=email, password=password)
    try:
        plant = await client.get_plant(plant_id)
        real_time = await client.get_real_time(plant_id)
    finally:
        await client.close()

    print(f"plant: name={plant.get('name')!r} status={plant.get('status')!r}")
    print(f"realTime: powerDailyGeneration={real_time.get('powerDailyGeneration')!r} kW")
    print(f"realTime: gridPower={real_time.get('gridPower')!r} kW")
    print(f"realTime: timestamp={real_time.get('timestamp')!r}")


def main() -> int:
    try:
        asyncio.run(_run())
    except SalicruAuthError as exc:
        print(f"auth failed: {exc}", file=sys.stderr)
        return 1
    except SalicruPlantError as exc:
        print(f"plant not accessible: {exc}", file=sys.stderr)
        return 1
    except SalicruConnectionError as exc:
        print(f"connection failed: {exc}", file=sys.stderr)
        return 1
    except SalicruApiError as exc:
        print(f"api error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
