"""
data_loader.py - FAST & RATE-LIMIT SAFE
Membaca seluruh data historis langsung dari 1 file utama (data/matches.json) di repo
muslih156-dot/skor60 menggunakan raw.githubusercontent.com (tanpa GitHub API listing
30+ file harian yang memicu rate limit 60 req/jam).
Dilengkapi @st.cache_data agar perpindahan filter di Streamlit instan (<1 detik).
"""

import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List

try:
    import streamlit as st
    _cache_data = st.cache_data
except Exception:
    def _cache_data(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

OLD_REPO = "muslih156-dot/skor60"
BRANCH = "main"
RAW_BASE = f"https://raw.githubusercontent.com/{OLD_REPO}/{BRANCH}/"


def _fetch_json(url: str, timeout: int = 15) -> Any:
    # Tambahkan query cache-buster per menit agar tombol Refresh mengambil data terbaru
    sep = "&" if "?" in url else "?"
    bust_url = f"{url}{sep}t={int(time.time() // 60)}"
    req = urllib.request.Request(
        bust_url,
        headers={
            "User-Agent": "skor60-app/2.2",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _extract_matches(data: Any) -> List[Dict[str, Any]]:
    if isinstance(data, dict):
        if isinstance(data.get("matches"), list):
            return data["matches"]
        for k in ("records", "data", "items"):
            if isinstance(data.get(k), list):
                return data[k]
        return []
    if isinstance(data, list):
        return data
    return []


@_cache_data(ttl=180, show_spinner=False)
def load_matches_from_old_repo() -> List[Dict[str, Any]]:
    """
    Mengambil seluruh histori pertandingan dari data/matches.json (fallback ke all_time.json).
    Di-cache selama 3 menit agar ganti filter/dropdown tidak memicu download ulang.
    """
    merged: Dict[str, Dict[str, Any]] = {}
    sources = ["data/matches.json", "data/archive/all_time.json"]

    for rel_path in sources:
        try:
            payload = _fetch_json(RAW_BASE + rel_path)
            matches = _extract_matches(payload)
            for m in matches:
                if not isinstance(m, dict):
                    continue
                mid = str(
                    m.get("match_id")
                    or m.get("id")
                    or f"{m.get('home_team')}-{m.get('away_team')}-{m.get('detected_at_utc')}"
                )
                merged[mid] = m
            if merged:
                break
        except Exception as e:
            print(f"[data_loader] gagal baca {rel_path}: {e}")

    records = list(merged.values())
    records.sort(
        key=lambda x: str(x.get("detected_at_utc") or x.get("trading_day") or ""),
        reverse=True,
    )
    return records


@_cache_data(ttl=120, show_spinner=False)
def load_scan_metadata() -> Dict[str, Any]:
    """
    Mengambil status scan terakhir dari data/scan_meta.json di repo bot skor60.
    Di-cache selama 2 menit.
    """
    try:
        data = _fetch_json(RAW_BASE + "data/scan_meta.json")
        if isinstance(data, dict):
            return data
    except Exception as e:
        print(f"[data_loader] gagal baca scan_meta.json: {e}")

    return {
        "scan_timestamp_wita": "BELUM TERSEDIA",
        "source_status": "LOADED_FROM_GITHUB",
        "live_matches_seen": 0,
    }
