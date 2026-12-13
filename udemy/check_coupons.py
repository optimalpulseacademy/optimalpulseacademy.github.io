#!/usr/bin/env python3
"""Daily check of the free Udemy coupons in udemy/courses.json.

Reads only public Udemy data (no login, no keys, no secrets).
For each course still marked "free":
  * after coupon_end            -> switch to "referral" (by date, no network needed)
  * coupon applied and price 0  -> stays "free"
  * coupon not applied or price > 0 (seats used up / coupon ended) -> switch to "referral"
  * anything else (blocked, error, odd answer) -> UNCLEAR: no switch, and the run fails
    so GitHub emails the repository owner that the check isn't working.
Writes udemy/courses.json only when a status changes.
"""
import json, sys, os, urllib.request, urllib.error
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "courses.json")
API = "https://www.udemy.com/api-2.0/course-landing-components/{id}/me/?components=price_text,redeem_coupon&couponCode={code}"


def fetch_public(course_id, code, timeout=30):
    req = urllib.request.Request(API.format(id=course_id, code=code), headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def decide(code, status, body):
    """Return ('free'|'not_free'|'unclear', detail)."""
    if status != 200:
        return "unclear", "HTTP %s" % status
    try:
        j = json.loads(body)
        attempts = j["redeem_coupon"]["discount_attempts"]
        price = j["price_text"]["data"]["pricing_result"]["price"]["amount"]
    except Exception as e:  # blocked page, captcha, changed format
        return "unclear", "unexpected answer (%s)" % type(e).__name__
    ours = [a for a in attempts if str(a.get("code", "")).upper() == code.upper()]
    if not ours:
        return "unclear", "coupon not in answer"
    applied = ours[0].get("status") == "applied"
    try:
        price = float(price)
    except Exception:
        return "unclear", "price missing"
    if applied and price == 0:
        return "free", "coupon applied, price 0"
    return "not_free", "coupon status %s, price %s" % (ours[0].get("status"), price)


def run(now=None, fetch=fetch_public, config=CONFIG):
    now = now or datetime.now(timezone.utc)
    data = json.load(open(config, encoding="utf-8"))
    changed, unclear, report = False, [], []
    for c in data["courses"]:
        if c.get("status") != "free":
            report.append("%s: already referral" % c["key"]); continue
        end = datetime.fromisoformat(c["coupon_end"])
        if now >= end:
            c["status"] = "referral"; changed = True
            report.append("%s: SWITCHED to referral (coupon end date passed)" % c["key"]); continue
        try:
            st, body = fetch(c["udemy_id"], c["coupon_code"])
        except urllib.error.HTTPError as e:
            st, body = e.code, ""
        except Exception as e:
            st, body = None, ""
            report.append("%s: request failed (%s)" % (c["key"], type(e).__name__))
        result, detail = decide(c["coupon_code"], st, body)
        if result == "free":
            report.append("%s: still free (%s)" % (c["key"], detail))
        elif result == "not_free":
            c["status"] = "referral"; changed = True
            report.append("%s: SWITCHED to referral (%s)" % (c["key"], detail))
        else:
            unclear.append(c["key"])
            report.append("%s: UNCLEAR, kept coupon link until %s (%s)" % (c["key"], c["coupon_end"], detail))
    if changed:
        with open(config, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False); f.write("\n")
    return changed, unclear, report


if __name__ == "__main__":
    changed, unclear, report = run()
    print("\n".join(report))
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write("changed=%s\n" % ("true" if changed else "false"))
            f.write("unclear=%s\n" % ("true" if unclear else "false"))
