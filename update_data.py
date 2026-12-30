#!/usr/bin/env python3
"""Fetch public index valuations and build static data for GitHub Pages.

Data source: 蛋卷基金公开指数估值接口.
No API key or server is required.
"""
from __future__ import annotations

import csv
import json
import math
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "docs" / "data"
LATEST_PATH = DATA_DIR / "latest.json"
HISTORY_PATH = DATA_DIR / "history.csv"

API_LIST = "https://danjuanfunds.com/djapi/index_eva/dj"
API_HISTORY = "https://danjuanfunds.com/djapi/index_eva/{metric}_history/{code}?day=all"
HEADERS = {
    "User-Agent": "index-valuation-dashboard/1.0 (public GitHub project)",
    "Accept": "application/json",
}

# Change this list when you want to add more indexes.
WATCHLIST = [
    {"code": "SH000300", "name": "沪深300", "etfs": "510300 / 159919", "market": "A股"},
    {"code": "SH000905", "name": "中证500", "etfs": "510500 / 159922", "market": "A股"},
    {"code": "SH000510", "name": "中证A500", "etfs": "159338 / 563360", "market": "A股"},
    {"code": "SH000903", "name": "中证100", "etfs": "159923", "market": "A股"},
    {"code": "SZ399006", "name": "创业板指", "etfs": "159915", "market": "A股"},
    {"code": "SZ399673", "name": "创业50", "etfs": "159949", "market": "A股"},
    {"code": "SH000688", "name": "科创50", "etfs": "588000", "market": "A股"},
    {"code": "CSI931643", "name": "双创50", "etfs": "159781", "market": "A股"},
    {"code": "SH000922", "name": "中证红利", "etfs": "515080", "market": "A股"},
    {"code": "CSIH30269", "name": "中证红利低波", "etfs": "512890", "market": "A股"},
    {"code": "", "name": "标普红利低波50", "etfs": "—", "market": "A股"},
    {"code": "NDX", "name": "纳斯达克100", "etfs": "513100 / 159501 / 159659 / 159696", "market": "美股"},
    {"code": "SP500", "name": "标普500", "etfs": "513500 / 159655", "market": "美股"},
    {"code": "HKHSTECH", "name": "恒生科技", "etfs": "513180 / 159742", "market": "港股"},
]


def request_json(url: str) -> dict[str, Any]:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if payload.get("result_code", 0) not in (0, None):
        raise RuntimeError(f"API result_code={payload['result_code']}: {url}")
    return payload


def percentile(values: list[float], current: float) -> float | None:
    values = [x for x in values if math.isfinite(x) and x > 0]
    if not values or not math.isfinite(current) or current <= 0:
        return None
    return round(sum(x < current for x in values) / len(values) * 100, 2)


def date_from_ms(value: Any) -> str:
    try:
        dt = datetime.fromtimestamp(float(value) / 1000, tz=timezone.utc) + timedelta(hours=8)
        return dt.date().isoformat()
    except (TypeError, ValueError, OSError):
        return datetime.now(timezone(timedelta(hours=8))).date().isoformat()


def fetch_history(code: str, metric: str) -> list[dict[str, Any]]:
    payload = request_json(API_HISTORY.format(metric=metric, code=code))
    key = f"index_eva_{metric}_growths"
    return payload.get("data", {}).get(key, []) or []


def load_history() -> list[dict[str, str]]:
    if not HISTORY_PATH.exists():
        return []
    with HISTORY_PATH.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def save_history(rows: list[dict[str, str]]) -> None:
    rows.sort(key=lambda r: (r["date"], r["code"]))
    with HISTORY_PATH.open("w", encoding="utf-8", newline="") as fh:
        fields = ["date", "code", "name", "pe", "pb", "pe_percentile", "pb_percentile"]
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = request_json(API_LIST)
    items = {item.get("index_code"): item for item in payload.get("data", {}).get("items", [])}
    history_rows = load_history()
    # One row per index and date; rerunning the workflow is safe.
    history_map = {(r.get("date", ""), r.get("code", "")): r for r in history_rows}

    results: list[dict[str, Any]] = []
    warnings: list[str] = []
    for spec in WATCHLIST:
        code = spec["code"]
        item = items.get(code)
        if not item:
            results.append({
                **spec,
                "code": code or "—",
                "date": None,
                "pe": None,
                "pb": None,
                "pe_percentile": None,
                "pb_percentile": None,
                "dividend_yield": None,
                "roe": None,
                "valuation": "unknown",
                "availability": "unavailable",
                "source": "当前公开估值接口未覆盖",
                "source_url": "https://danjuanfunds.com/djmodule/value-center",
            })
            warnings.append(f"{spec['name']}：当前公开接口未覆盖，页面保留名称但暂无估值数据")
            continue

        pe = float(item.get("pe") or 0)
        pb = float(item.get("pb") or 0)
        try:
            pe_hist = fetch_history(code, "pe")
            pb_hist = fetch_history(code, "pb")
        except Exception as exc:  # keep the dashboard usable if one history request fails
            warnings.append(f"{code} 历史数据失败: {exc}")
            pe_hist, pb_hist = [], []

        pe_values = [float(x.get("pe") or 0) for x in pe_hist]
        pb_values = [float(x.get("pb") or 0) for x in pb_hist]
        pe_pct = percentile(pe_values, pe)
        pb_pct = percentile(pb_values, pb)
        if pe_pct is None and item.get("pe_percentile") is not None:
            pe_pct = round(float(item["pe_percentile"]) * 100, 2)
        if pb_pct is None and item.get("pb_percentile") is not None:
            pb_pct = round(float(item["pb_percentile"]) * 100, 2)

        date = date_from_ms(item.get("ts"))
        result = {
            **spec,
            "code": code,
            "date": date,
            "pe": pe or None,
            "pb": pb or None,
            "pe_percentile": pe_pct,
            "pb_percentile": pb_pct,
            "dividend_yield": (float(item.get("yeild")) * 100) if item.get("yeild") else None,
            "roe": (float(item.get("roe")) * 100) if item.get("roe") else None,
            "valuation": item.get("eva_type") or "unknown",
            "availability": "available",
            "source": "蛋卷基金公开指数估值接口",
            "source_url": "https://danjuanfunds.com/djmodule/value-center",
        }
        results.append(result)
        history_map[(date, code)] = {
            "date": date,
            "code": code,
            "name": spec["name"],
            "pe": "" if pe <= 0 else f"{pe:.6f}",
            "pb": "" if pb <= 0 else f"{pb:.6f}",
            "pe_percentile": "" if pe_pct is None else f"{pe_pct:.2f}",
            "pb_percentile": "" if pb_pct is None else f"{pb_pct:.2f}",
        }
        time.sleep(0.15)

    if not results:
        raise RuntimeError("没有取得任何指数数据")

    save_history(list(history_map.values()))
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))
    latest = {
        "generated_at": now.isoformat(timespec="seconds"),
        "data_source": "蛋卷基金公开指数估值接口",
        "source_url": "https://danjuanfunds.com/djmodule/value-center",
        "watchlist": results,
        "warnings": warnings,
    }
    LATEST_PATH.write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"写入 {LATEST_PATH}，共 {len(results)} 个指数；历史记录 {len(history_map)} 条")
    if warnings:
        print("警告:")
        for warning in warnings:
            print(f"- {warning}")


if __name__ == "__main__":
    main()

