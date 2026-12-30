"""Stage 3: host-based features — DNS resolution, DNS metadata, geo/ASN, WHOIS.

Ports of host-based-features/{get_IP,get_DNS,get_GEO,get_whois_DATES,run_whois}.py,
merged into single cached passes:

- DNS resolution + A/NS records share one dnspython lookup per domain
  (original scripts resolved twice: socket.gethostbyname + dnspython)
- ONE whois.whois() call per domain yields dates + registrar + registrant
  (original scripts queried WHOIS twice per domain)
- All results persist in SQLite caches (app.db) keyed by domain/IP so
  re-uploads and overlapping domains skip network calls entirely.
"""

import time
from datetime import datetime
from typing import Callable

import pandas as pd
import requests

from .. import db as db_module
from ..config import Settings

ProgressFn = Callable[[int, int], None]

IPINFO_URL = "https://ipinfo.io/{ip}/json"


def _noop(*_):
    pass


# ---------------------------------------------------------------- DNS / IP --
def fetch_dns_info(domain: str, settings: Settings) -> dict:
    """One dnspython pass -> {ip, ttl, ip_count, ns_count}."""
    import dns.resolver

    result = {"ip": None, "ttl": None, "ip_count": 0, "ns_count": 0}
    try:
        answers = dns.resolver.resolve(domain, "A", lifetime=settings.dns_timeout_seconds)
        result["ttl"] = float(answers.rrset.ttl)
        ips = sorted({r.to_text() for r in answers})
        result["ip_count"] = len(ips)
        if ips:
            result["ip"] = ips[0]
    except Exception:
        pass
    try:
        ns_answers = dns.resolver.resolve(domain, "NS", lifetime=settings.dns_timeout_seconds)
        result["ns_count"] = len(ns_answers)
    except Exception:
        pass
    return result


def enrich_dns(df: pd.DataFrame, database: db_module.Database,
               settings: Settings, progress: ProgressFn = _noop) -> pd.DataFrame:
    """Fill IP (where missing) and add DNS TTL / IP Count / NS Count per Domain."""
    df = df.copy()
    df["IP"] = df.get("IP", pd.Series([""] * len(df))).fillna("").astype(str)
    df["Domain"] = df.get("Domain", pd.Series([""] * len(df))).fillna("").astype(str)

    domains = sorted({d for d in df["Domain"] if d})
    info: dict[str, dict] = {}
    for i, domain in enumerate(domains):
        cached = database.get_dns(domain)
        if cached:
            info[domain] = {
                "ip": cached["ip"], "ttl": cached["ttl"],
                "ip_count": cached["ip_count"] or 0, "ns_count": cached["ns_count"] or 0,
            }
        else:
            res = fetch_dns_info(domain, settings)
            database.put_dns(domain, res["ip"], res["ttl"], res["ip_count"], res["ns_count"])
            info[domain] = res
            time.sleep(settings.lookup_delay_seconds)
        if (i + 1) % 25 == 0 or i + 1 == len(domains):
            progress(i + 1, len(domains))

    # Fill missing IPs from resolution
    mask_missing = (df["IP"].str.strip() == "") & (df["Domain"] != "")
    df.loc[mask_missing, "IP"] = df.loc[mask_missing, "Domain"].map(
        lambda d: (info.get(d) or {}).get("ip") or ""
    )

    for col in ("DNS TTL", "IP Count", "NS Count"):
        df[col] = None
    for col, key in (("DNS TTL", "ttl"), ("IP Count", "ip_count"), ("NS Count", "ns_count")):
        df[col] = df["Domain"].map(lambda d: (info.get(d) or {}).get(key) if d else None)

    return df


# -------------------------------------------------------------------- GEO --
def _fetch_geo(ip: str, settings: Settings) -> dict:
    try:
        resp = requests.get(
            IPINFO_URL.format(ip=ip),
            headers={"Authorization": f"Bearer {settings.ipinfo_token}"},
            timeout=10,
        )
        data = resp.json()
        loc = data.get("loc") or ""
        lat = lon = None
        if "," in loc:
            try:
                lat_s, lon_s = loc.split(",", 1)
                lat, lon = float(lat_s), float(lon_s)
            except ValueError:
                pass
        return {
            "country": data.get("country"),
            "latitude": lat,
            "longitude": lon,
            "organization": data.get("org"),
        }
    except Exception:
        return {"country": None, "latitude": None, "longitude": None, "organization": None}


def enrich_geo(df: pd.DataFrame, database: db_module.Database,
               settings: Settings, progress: ProgressFn = _noop) -> pd.DataFrame:
    """Add Country / Latitude / Longitude / Organization per unique IP."""
    df = df.copy()
    for col in ("Country", "Latitude", "Longitude", "Organization"):
        df[col] = None

    if not settings.ipinfo_token:
        return df  # GEO disabled until IPINFO_TOKEN is configured

    ips = sorted({ip for ip in df["IP"].fillna("").astype(str).str.strip() if ip})
    geo: dict[str, dict] = {}
    for i, ip in enumerate(ips):
        cached = database.get_geo(ip)
        if cached:
            geo[ip] = {
                "country": cached["country"], "latitude": cached["latitude"],
                "longitude": cached["longitude"], "organization": cached["organization"],
            }
        else:
            res = _fetch_geo(ip, settings)
            database.put_geo(ip, res["country"], res["latitude"], res["longitude"], res["organization"])
            geo[ip] = res
            time.sleep(settings.lookup_delay_seconds)
        if (i + 1) % 25 == 0 or i + 1 == len(ips):
            progress(i + 1, len(ips))

    for col, key in (("Country", "country"), ("Latitude", "latitude"),
                     ("Longitude", "longitude"), ("Organization", "organization")):
        df[col] = df["IP"].map(lambda ip: (geo.get(str(ip).strip()) or {}).get(key) if str(ip).strip() else None)
    return df


# ------------------------------------------------------------------ WHOIS --
def _clean_text(value) -> str | None:
    """Port of run_whois.py encoding handling -> plain str or None."""
    if value is None:
        return None
    if isinstance(value, list):
        value = value[0] if value else None
    if value is None:
        return None
    if isinstance(value, bytes):
        for enc in ("utf-8", "gb2312", "gbk", "big5", "latin1"):
            try:
                return value.decode(enc)
            except UnicodeDecodeError:
                continue
        return None
    return str(value)


def _fetch_whois(domain: str, settings: Settings) -> dict:
    import whois

    result = {"creation": None, "expiration": None, "registrar": None, "registrant": None}
    try:
        w = whois.whois(domain)
        creation = w.creation_date
        expiry = w.expiration_date
        if isinstance(creation, list):
            creation = creation[0] if creation else None
        if isinstance(expiry, list):
            expiry = expiry[0] if expiry else None
        if isinstance(creation, datetime):
            result["creation"] = creation.date().isoformat()
        elif creation:
            result["creation"] = str(creation)
        if isinstance(expiry, datetime):
            result["expiration"] = expiry.date().isoformat()
        elif expiry:
            result["expiration"] = str(expiry)
        result["registrar"] = _clean_text(w.registrar)
        result["registrant"] = _clean_text(w.name)
    except Exception:
        pass
    return result


def enrich_whois(df: pd.DataFrame, database: db_module.Database,
                 settings: Settings, progress: ProgressFn = _noop) -> pd.DataFrame:
    """Add Domain Age (days), Domain Expiration Date, Registrar, Registrant."""
    df = df.copy()
    df["Domain"] = df.get("Domain", pd.Series([""] * len(df))).fillna("").astype(str)

    domains = sorted({d for d in df["Domain"] if d})
    info: dict[str, dict] = {}
    for i, domain in enumerate(domains):
        cached = database.get_whois(domain)
        if cached:
            registrant = None
            if cached.get("registrant"):
                try:
                    import json
                    registrant = json.loads(cached["registrant"])
                except Exception:
                    registrant = cached["registrant"]
            info[domain] = {
                "creation": cached["creation_date"], "expiration": cached["expiration_date"],
                "registrar": cached["registrar"], "registrant": registrant,
            }
        else:
            res = _fetch_whois(domain, settings)
            database.put_whois(domain, res["creation"], res["expiration"],
                               res["registrar"], res["registrant"])
            info[domain] = res
            time.sleep(settings.lookup_delay_seconds)
        if (i + 1) % 10 == 0 or i + 1 == len(domains):
            progress(i + 1, len(domains))

    now = datetime.now()

    def _age_days(creation):
        if not creation:
            return None
        try:
            dt = datetime.fromisoformat(str(creation)[:10])
            return (now - dt).days
        except Exception:
            return None

    df["Domain Creation Date"] = df["Domain"].map(lambda d: (info.get(d) or {}).get("creation") if d else None)
    df["Domain Expiration Date"] = df["Domain"].map(lambda d: (info.get(d) or {}).get("expiration") if d else None)
    df["Domain Age (days)"] = df["Domain Creation Date"].map(_age_days)
    df["Registrar"] = df["Domain"].map(lambda d: (info.get(d) or {}).get("registrar") if d else None)
    df["Registrant"] = df["Domain"].map(lambda d: (info.get(d) or {}).get("registrant") if d else None)
    return df
