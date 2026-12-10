from __future__ import annotations

import datetime
import json
from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


def normalize_api_response(
    resp: ApiResponse[T],
    converter: Json2Orm3DGamaQRIndexHash | None = None,
    record_id: str = "hostinger_api_resp",
    cell_id: str = "hostinger_gateway",
    ipv8_addr: str | None = None,
    utc_dt: datetime.datetime | None = None,
) -> dict[str, Any]:
    """Wandelt eine hostinger_api.ApiResponse in ein DOM-/Gateway-kompatibles Dict um."""
    payload: Any = resp.data
    if isinstance(payload, BaseModel):
        payload = payload.model_dump(mode="json")
    elif hasattr(payload, "to_dict") and callable(getattr(payload, "to_dict")):
        payload = payload.to_dict()
    elif isinstance(payload, (bytes, bytearray)):
        try:
            payload = json.loads(payload.decode("utf-8"))
        except Exception:
            payload = payload.decode("utf-8", errors="replace")

    dom_view = JsonPathDunder(payload) if isinstance(payload, (dict, list)) else None
    out: dict[str, Any] = {
        "ok": 200 <= resp.status_code < 300,
        "status_code": resp.status_code,
        "headers": dict(resp.headers) if resp.headers else {},
        "data": payload,
        "raw_bytes": len(resp.raw_data),
    }

    if converter is not None:
        rec = converter.convert_item(
            item={
                "id": record_id,
                "cell_id": cell_id,
                "orm_model": "EmulationDomRecord",
                "weight": 1.0 if out["ok"] else 0.25,
                "status_code": resp.status_code,
                "has_json_dom": dom_view is not None,
            },
            ipv8_addr=ipv8_addr,
            utc_dt=utc_dt,
        )
        out["spatial_record"] = converter.to_orm_payload(rec)

    return out
