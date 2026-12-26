#!/usr/bin/env python3
"""Simulated ServiceNow Table API for change_request. Made-up data only.

Shapes come from ServiceNow's documentation, NOT from a recorded instance: answers are wrapped in "result", every value is text,
create answers 201, a missing record 404, an empty search 200 with an empty list. Passing here does not prove the real service.

Admin calls (test only): POST /_admin/set {...} changes the switches below; GET /_admin/state returns calls and records;
POST /_admin/edit {"correlation_id": ..., "fields": {...}} changes a record as a person in ServiceNow would; POST /_admin/seed {...} adds one;
POST /_admin/remove {"correlation_id": ...} deletes one there.
  lose_create: store the record, then answer 500          hide: records can be written but not read (missing read right)
  ignore_filter: a search returns the whole table         deny: every call answers 401
"""
import json, re, sys, threading, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LOCK, CALLS, RECORDS = threading.Lock(), [], {}
SWITCH = {"lose_create": False, "hide": False, "ignore_filter": False, "deny": False}
BASE = "/api/now/table/change_request"


def record(fields):
    r = {k: "" for k in ("short_description description justification implementation_plan backout_plan test_plan "
                         "assignment_group start_date end_date correlation_id").split()}
    r.update({"type": "normal", "state": "-5", "approval": "not requested", "sys_id": uuid.uuid4().hex,
              "number": "CHG%07d" % (30001 + len(RECORDS))})
    r.update({k: str(v) for k, v in fields.items()})
    RECORDS[r["sys_id"]] = r
    return r


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def out(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def missing(self):
        self.out(404, {"error": {"message": "No Record found", "detail": "Record doesn't exist or ACL restricts the record retrieval"}, "status": "failure"})

    def handle_any(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)); body = json.loads(raw) if raw else {}
        m = self.command
        with LOCK:
            if u.path == "/healthz": return self.out(200, {})
            if u.path == "/_admin/state": return self.out(200, {"calls": CALLS, "records": list(RECORDS.values())})
            if u.path == "/_admin/set": SWITCH.update(body); return self.out(200, SWITCH)
            if u.path == "/_admin/seed": return self.out(200, record(body))
            if u.path == "/_admin/remove":
                for k in [k for k, r in RECORDS.items() if r["correlation_id"] == body["correlation_id"]]: del RECORDS[k]
                return self.out(200, {})
            if u.path == "/_admin/edit":
                for r in RECORDS.values():
                    if r["correlation_id"] == body["correlation_id"]: r.update(body["fields"])
                return self.out(200, {})
            CALLS.append({"m": m, "path": u.path, "q": q, "body": body, "auth": (self.headers.get("Authorization") or "").split(" ")[0]})
            if SWITCH["deny"] or not self.headers.get("Authorization"):
                return self.out(401, {"error": {"message": "User Not Authenticated", "detail": "Required to provide Auth information"}, "status": "failure"})
            pick = lambda r: {k: v for k, v in r.items() if k in q["sysparm_fields"].split(",")} if q.get("sysparm_fields") else r
            if u.path == BASE and m == "GET":
                want = re.fullmatch(r"correlation_id=([^^]*)", q.get("sysparm_query", ""))
                rows = [r for r in RECORDS.values() if SWITCH["ignore_filter"] or not want or r["correlation_id"] == want.group(1)]
                rows = [] if SWITCH["hide"] else rows[:int(q.get("sysparm_limit", 10000))]
                return self.out(200, {"result": [pick(r) for r in rows]})
            if u.path == BASE and m == "POST":
                r = record(body)
                if SWITCH["lose_create"]: return self.out(500, {"error": {"message": "lost", "detail": ""}, "status": "failure"})
                return self.out(201, {"result": pick(r)})
            r = RECORDS.get(u.path.rsplit("/", 1)[-1])
            if not r or SWITCH["hide"]: return self.missing()
            if m == "GET": return self.out(200, {"result": pick(r)})
            if m == "PATCH": r.update({k: str(v) for k, v in body.items()}); return self.out(200, {"result": pick(r)})
            if m == "DELETE": del RECORDS[r["sys_id"]]; self.send_response(204); self.end_headers(); return
            self.out(405, {})
    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = handle_any


ThreadingHTTPServer(("", int(sys.argv[1])), H).serve_forever()
