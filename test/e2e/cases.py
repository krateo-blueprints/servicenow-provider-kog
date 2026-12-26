#!/usr/bin/env python3
"""End-to-end cases against the simulated ServiceNow. Usage: cases.py ADMIN_URL NAMESPACE. Prints one RESULT line per case."""
import json, subprocess, sys, time, urllib.request
URL, NS = sys.argv[1], sys.argv[2]
KIND = "changerequests.servicenow.ogen.krateo.io"
SETTLE = 75  # more than two checks of the operator, which run every 30 s
bad = []


def admin(path, body=None):
    r = urllib.request.Request(URL + "/_admin/" + path, data=None if body is None else json.dumps(body).encode(), method="GET" if body is None else "POST")
    return json.load(urllib.request.urlopen(r, timeout=10))


def kubectl(*a, data=None):
    return subprocess.run(["kubectl", "-n", NS, *a], input=data, capture_output=True, text=True)


VERSION = json.loads(kubectl("get", "crd", KIND, "-o", "json").stdout)["spec"]["versions"][0]["name"]


def apply(name, ref, **f):
    o = {"apiVersion": "servicenow.ogen.krateo.io/" + VERSION, "kind": "ChangeRequest", "metadata": {"name": name, "namespace": NS},
         "spec": {"configurationRef": {"name": "e2e", "namespace": NS}, "correlation_id": ref, "short_description": "Test " + name, **f}}
    r = kubectl("apply", "-f", "-", data=json.dumps(o))
    if r.returncode: raise RuntimeError(r.stderr)


def get(name): return json.loads(kubectl("get", KIND, name, "-o", "json").stdout or "{}")
def ready(name): return next((c for c in get(name).get("status", {}).get("conditions", []) if c["type"] == "Ready"), {})


def until(what, fn, limit=150):
    end = time.time() + limit
    while time.time() < end:
        if fn(): return
        time.sleep(3)
    raise RuntimeError("timed out: " + what)


def calls(m, ref=None, since=0):
    s = admin("state"); ids = {r["sys_id"] for r in s["records"] if r["correlation_id"] == ref}
    return [c for c in s["calls"][since:] if c["m"] == m and (ref is None or c["body"].get("correlation_id") == ref or c["path"].rsplit("/", 1)[-1] in ids)]


def rec(ref): return [r for r in admin("state")["records"] if r["correlation_id"] == ref]
def check(ok, why):
    if not ok: raise RuntimeError(why)


def lifecycle():
    apply("life", "e2e/life", description="first")
    until("Ready", lambda: ready("life").get("status") == "True")
    st, r = get("life")["status"], rec("e2e/life")
    check(len(r) == 1 and st["number"] == r[0]["number"] and st["state"] == "-5" and r[0]["sys_id"] in st["link"], "status differs from the record: %s" % st)
    time.sleep(SETTLE)
    check(len(calls("POST", "e2e/life")) == 1 and not calls("PATCH", "e2e/life"), "writes although nothing changed")
    admin("edit", {"correlation_id": "e2e/life", "fields": {"state": "-1", "approval": "approved"}})
    until("approval shown", lambda: get("life")["status"].get("approval") == "approved")
    check(not calls("PATCH", "e2e/life"), "somebody's approval caused a write")
    apply("life", "e2e/life", description="second")
    until("change sent", lambda: rec("e2e/life")[0]["description"] == "second")
    body = calls("PATCH", "e2e/life")[0]["body"]
    check(not set(body) & {"state", "approval", "correlation_id", "type", "sys_id", "number"}, "update sends too much: %s" % sorted(body))
    check(rec("e2e/life")[0]["approval"] == "approved", "approval was undone")
    n = len(calls("PATCH", "e2e/life")); time.sleep(SETTLE)
    check(len(calls("PATCH", "e2e/life")) == n, "keeps writing after the change")
    kubectl("delete", KIND, "life", "--timeout=120s")
    check(not get("life") and len(rec("e2e/life")) == 1 and not calls("DELETE"), "deleting in Kubernetes must keep the record")


def adopts_existing():
    admin("seed", {"correlation_id": "e2e/old", "short_description": "Test old"})
    apply("old", "e2e/old"); until("Ready", lambda: ready("old").get("status") == "True")
    check(not calls("POST", "e2e/old") and len(rec("e2e/old")) == 1, "created a second record")


def two_matches():
    for _ in range(2): admin("seed", {"correlation_id": "e2e/two", "short_description": "somebody's"})
    apply("two", "e2e/two"); time.sleep(SETTLE)
    check(len(rec("e2e/two")) == 2 and not calls("PATCH", "e2e/two") and ready("two").get("status") != "True", "guessed between two records")


def refused_reference():
    n = len(admin("state")["calls"]); apply("inject", "x^ORstate=-5"); time.sleep(SETTLE)
    s = admin("state")["calls"][n:]
    check(not [c for c in s if "^" in c["q"].get("sysparm_query", "") or c["body"].get("correlation_id", "").startswith("x^")], "a second condition reached ServiceNow")
    check(ready("inject").get("status") != "True", "looks fine although refused")


def switched(name, switch, most, why):
    def run():
        admin("set", {switch: True})
        try:
            apply(name, "e2e/" + name); time.sleep(SETTLE)
            check(len(calls("POST", "e2e/" + name)) <= most and ready(name).get("status") != "True" or name == "lost" and len(rec("e2e/lost")) == 1, why + ": %d creates, %s" % (len(calls("POST", "e2e/" + name)), ready(name).get("reason")))
        finally: admin("set", {switch: False})
        if name in ("lost", "denied"):
            until("recovers", lambda: ready(name).get("status") == "True", 400)
        check(len(rec("e2e/" + name)) <= 1, "duplicate record")
        print("  %s afterwards: %s %s" % (name, ready(name).get("status"), ready(name).get("reason")))
    return run


def message(name): return "%s: %s" % (ready(name).get("reason"), str(ready(name).get("message"))[:260])


def unreadable():
    """The login may create records but not read them."""
    admin("set", {"hide": True})
    try:
        for n in ("hidden", "hidden2"): apply(n, "e2e/" + n)
        time.sleep(SETTLE)
        print("  while unreadable: " + message("hidden"))
        for n in ("hidden", "hidden2"):
            c = len(calls("POST", "e2e/" + n)); check(c <= 1, "%s: %d creates" % (n, c)); check(ready(n).get("status") != "True", n + " looks fine")
        kubectl("delete", KIND, "hidden2", "--timeout=60s"); gone = not get("hidden2")
        print("  resource can be deleted while its record is unreadable: %s" % gone)
    finally: admin("set", {"hide": False})
    until("recovers when readable", lambda: ready("hidden").get("status") == "True", 400)
    check(len(rec("e2e/hidden")) == 1, "duplicate record")
    check(gone, "the resource can't be deleted while its record is unreadable")


def deleted_there():
    apply("gone", "e2e/gone"); until("Ready", lambda: ready("gone").get("status") == "True")
    admin("remove", {"correlation_id": "e2e/gone"}); time.sleep(SETTLE)
    print("  after deletion in ServiceNow: " + message("gone"))
    check(len(calls("POST", "e2e/gone")) == 1, "created again although somebody deleted it"); check(ready("gone").get("status") != "True", "looks fine although deleted")
    kubectl("delete", KIND, "gone", "--timeout=60s"); check(not get("gone"), "the resource can't be deleted")


CASES = {"lifecycle": lifecycle, "adopts-existing": adopts_existing, "two-matches": two_matches, "refused-reference": refused_reference,
         "lost-answer": switched("lost", "lose_create", 1, "created twice"),
         "filter-ignored": switched("ignored", "ignore_filter", 0, "created although the search was unreliable"),
         "no-read-right": unreadable, "deleted-there": deleted_there,
         "sign-in-refused": switched("denied", "deny", 0, "wrote without a sign-in")}
admin("seed", {"correlation_id": "", "short_description": "somebody else's record"})
for n, f in CASES.items():
    t = time.time()
    try: f(); r = "PASS"
    except Exception as e: r = "FAIL " + str(e)[:400]; bad.append(n)
    print("RESULT %-18s %s (%ds)" % (n, r, time.time() - t), flush=True)
sys.exit(bool(bad))
