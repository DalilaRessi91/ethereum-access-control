"""Normalise the raw output of every tool into one CSV of findings.

Output: results/derived/findings.csv and run_status.csv with one row per finding:
  tool, input_id, rule, line, function, contract, in_case_code, message
`function`/`contract` are recovered from the line number with a brace-matching
scan of the analysed source (the flattened file the tool received); for tools
that report a function name themselves that name is used. `in_case_code` is
False for findings located in inlined library code (OpenZeppelin), which are
kept but not used for scoring.
"""
import csv, glob, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INPUTS = os.path.join(ROOT, "tool_inputs")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import raw_outputs
_TMP = tempfile.TemporaryDirectory()  # the raw outputs, extracted from results/raw/<tool>.tar.xz
XR = _TMP.name
SB = os.path.join(XR, "smartbugs")
OUT = os.path.join(ROOT, "results", "derived")

DECL = re.compile(r"^\s*(function\s+([A-Za-z_$][\w$]*)|modifier\s+([A-Za-z_$][\w$]*)|constructor\s*\(|fallback\s*\(|receive\s*\(|function\s*\()")
CONTRACT = re.compile(r"^\s*(abstract\s+)?(contract|library|interface)\s+([A-Za-z_$][\w$]*)")


def source_of(input_id):
    ds = "dlt" if input_id.startswith("v1_") else "pairs"
    files = glob.glob(os.path.join(INPUTS, ds, input_id, "*.sol"))
    return files[0] if files else None


def original_contracts(input_id):
    """Names of contracts declared in the case's own (non-flattened) source."""
    import csv as _c
    for r in _c.DictReader(open(os.path.join(INPUTS, "inputs.csv"))):
        if r["input_id"] == input_id:
            src = open(os.path.join(ROOT, r["source"])).read()
            return set(m.group(3) for m in map(CONTRACT.match, src.splitlines()) if m)
    return set()


_layout_cache = {}
def layout(path):
    """Map each line to (contract, function)."""
    if path in _layout_cache:
        return _layout_cache[path]
    lines = open(path, errors="replace").read().splitlines()
    owner = [(None, None)] * (len(lines) + 2)
    depth = 0
    contract, c_depth = None, None
    func, f_depth = None, None
    pending_func = None
    for i, raw in enumerate(lines, start=1):
        line = re.sub(r"//.*", "", raw)
        m = CONTRACT.match(line)
        if m and contract is None:
            contract, c_depth = m.group(3), depth
        d = DECL.match(line)
        if d and contract is not None and func is None:
            if d.group(2):
                name = d.group(2)
            elif d.group(3):
                name = d.group(3)
            elif "constructor" in d.group(1):
                name = "constructor"
            elif "fallback" in d.group(1):
                name = "fallback"
            elif "receive" in d.group(1):
                name = "receive"
            else:
                name = "fallback"  # 0.4 unnamed fallback `function() ...`
            pending_func = name
        owner[i] = (contract, pending_func or func)
        for ch in line:
            if ch == "{":
                depth += 1
                if pending_func is not None and func is None:
                    func, f_depth, pending_func = pending_func, depth - 1, None
            elif ch == "}":
                depth -= 1
                if func is not None and depth == f_depth:
                    func, f_depth = None, None
                if contract is not None and depth == c_depth:
                    contract, c_depth = None, None
        if pending_func is not None and line.rstrip().endswith(";"):
            pending_func = None  # declaration without body (interface/abstract)
    _layout_cache[path] = owner
    return owner


def locate(input_id, line):
    p = source_of(input_id)
    if p is None or line is None:
        return None, None
    lay = layout(p)
    if 0 < line < len(lay):
        return lay[line]
    return None, None


ROWS = []
def add(tool, input_id, rule, line=None, function=None, contract=None, message=""):
    try:
        line = int(line) if line not in (None, "") else None
    except ValueError:
        line = None
    c, f = locate(input_id, line)
    contract = contract or c
    function = function or f
    if function:
        function = function.split("(")[0].split(".")[-1]
    case_contracts = _orig.setdefault(input_id, original_contracts(input_id))
    in_case = contract in case_contracts if contract else None
    ROWS.append(dict(tool=tool, input_id=input_id, rule=rule, line=line, function=function,
                     contract=contract, in_case_code=in_case, message=(message or "")[:200].replace("\n", " ")))
_orig = {}


def ids_from(folder, ext):
    return sorted(os.path.basename(f)[: -len(ext)] for f in glob.glob(os.path.join(folder, "*" + ext)))

STATUS = []   # tool, input_id, status, detail
# status values: ok (completed), partial (completed on part of the input, e.g. parse
# errors), timeout, fail (crash / error / no usable output)
def status(tool, input_id, ok, detail=""):
    st = ok if isinstance(ok, str) else ("ok" if ok else "fail")
    STATUS.append(dict(tool=tool, input_id=input_id, status=st, detail=detail[:200].replace("\n", " ")))

def tail_exit(text):
    import re as _re
    m = _re.findall(r"exit (\d+)", text[-400:])
    return int(m[-1]) if m else None


def parse_slither():
    d0 = os.path.join(XR, "slither")
    for iid in ids_from(d0, ".json"):
        d = json.load(open(os.path.join(d0, iid + ".json")))
        status("slither", iid, bool(d.get("success")), str(d.get("error") or ""))
        for det in (d.get("results") or {}).get("detectors", []):
            fn, ln, ct = None, None, None
            for el in det.get("elements", []):
                sm = el.get("source_mapping") or {}
                if el.get("type") == "function":
                    fn = el.get("name"); ct = (el.get("type_specific_fields") or {}).get("parent", {}).get("name")
                    ln = (sm.get("lines") or [None])[0]
                    break
                if ln is None and sm.get("lines"):
                    ln = sm["lines"][0]
            add("slither", iid, det["check"], ln, fn, ct, det.get("description", ""))


def parse_semgrep():
    d0 = os.path.join(XR, "semgrep")
    for iid in ids_from(d0, ".json"):
        try:
            d = json.load(open(os.path.join(d0, iid + ".json")))
        except Exception as e:
            status("semgrep", iid, False, str(e)); continue
        status("semgrep", iid, not d.get("errors"), json.dumps(d.get("errors"))[:200] if d.get("errors") else "")
        for r in d.get("results", []):
            add("semgrep", iid, r["check_id"].split(".")[-1], r["start"]["line"], message=r["extra"].get("message", ""))


def parse_solhint():
    d0 = os.path.join(XR, "solhint")
    for iid in ids_from(d0, ".json"):
        txt = open(os.path.join(d0, iid + ".json")).read()
        err = open(os.path.join(d0, iid + ".log")).read() if os.path.exists(os.path.join(d0, iid + ".log")) else ""
        i = txt.find("[")
        if i < 0 or "Error" in err:
            status("solhint", iid, "fail", (err.strip().splitlines() or ["no JSON report"])[0]); continue
        try:
            arr = json.loads(txt[i:])
        except Exception as e:
            status("solhint", iid, "fail", str(e)); continue
        status("solhint", iid, "ok")
        for m in arr:
            if isinstance(m, dict) and m.get("ruleId"):
                add("solhint", iid, m["ruleId"], m.get("line"), message=m.get("message", ""))


def parse_smartcheck():
    d0 = os.path.join(XR, "smartcheck")
    for iid in ids_from(d0, ".txt"):
        txt = open(os.path.join(d0, iid + ".txt"), errors="replace").read()
        if "Exception in thread" in txt:
            status("smartcheck", iid, "fail", "java exception")
        elif re.search(r"mismatched input|extraneous input|no viable alternative|token recognition error", txt):
            status("smartcheck", iid, "partial", "grammar does not parse the whole file (Solidity >= 0.6 constructs)")
        else:
            status("smartcheck", iid, "ok")
        for m in re.finditer(r"ruleId: (\S+)\npatternId: \S+\nseverity: \d+\nline: (\d+)", txt):
            add("smartcheck", iid, m.group(1), m.group(2))


def parse_mythril():
    d0 = os.path.join(XR, "mythril")
    for iid in ids_from(d0, ".json"):
        try:
            d = json.load(open(os.path.join(d0, iid + ".json")))
        except Exception as e:
            err = open(os.path.join(d0, iid + ".err")).read()[-200:] if os.path.exists(os.path.join(d0, iid + ".err")) else ""
            status("mythril", iid, False, "no json " + err); continue
        ex = tail_exit(open(os.path.join(d0, iid + ".err")).read()) if os.path.exists(os.path.join(d0, iid + ".err")) else None
        if ex == 142:
            status("mythril", iid, "timeout", "900 s")
        else:
            status("mythril", iid, d.get("success", True) and not d.get("error"), str(d.get("error") or ""))
        for x in d.get("issues", []):
            add("mythril", iid, f'SWC-{x.get("swc-id")} {x.get("title")}', x.get("lineno"), x.get("function"), x.get("contract"), x.get("description", ""))


def parse_achecker():
    d0 = os.path.join(XR, "achecker")
    for iid in ids_from(d0, ".txt"):
        txt = open(os.path.join(d0, iid + ".txt"), errors="replace").read()
        ex = tail_exit(txt)
        if ex == 142:
            status("achecker", iid, "timeout", "time budget exceeded")
        elif ex == 0 and "Violated-AC-Check" in txt and "Missing-AC-Check" in txt:
            status("achecker", iid, "ok")
        else:
            status("achecker", iid, "fail", txt.strip().splitlines()[-2] if len(txt.strip().splitlines()) > 1 else txt[-200:])
        section = None
        for line in txt.splitlines():
            if "Violated-AC-Check" in line: section = "violated"
            elif "Missing-AC-Check" in line: section = "missing"
            m = re.search(r"(Violated|Missing) access control check in function (\S+)", line)
            if m:
                add("achecker", iid, f"{m.group(1).lower()}-ac-check", function=m.group(2), message=line.strip())
            m = re.search(r"Attacker can make changes to AC item .* in function (\S+)", line)
            if m:
                add("achecker", iid, f"{section}-ac-item-change", function=m.group(1), message=line.strip())
            m = re.search(r"(Unprotected|Unsafe|Tainted)[^\n]* in function (\S+)", line)
            if m and "access control check" not in line:
                add("achecker", iid, "achecker-other", function=m.group(2), message=line.strip())


def parse_aderyn():
    d0 = os.path.join(XR, "aderyn")
    for iid in ids_from(d0, ".json"):
        try:
            d = json.load(open(os.path.join(d0, iid + ".json")))
        except Exception as e:
            status("aderyn", iid, False, str(e)); continue
        log = open(os.path.join(d0, iid + ".log")).read() if os.path.exists(os.path.join(d0, iid + ".log")) else ""
        ex = tail_exit(log)
        units = d.get("files_summary", {}).get("total_source_units", 0)
        status("aderyn", iid, "timeout" if ex == 124 else ("ok" if ex == 0 and units > 0 else "fail"), "" if ex == 0 else f"exit {ex}")
        for sev in ("high_issues", "low_issues"):
            for iss in d.get(sev, {}).get("issues", []):
                for inst in iss.get("instances", []):
                    add("aderyn", iid, iss["detector_name"], inst.get("line_no"), message=iss.get("title", ""))


def parse_wake():
    d0 = os.path.join(XR, "wake")
    for iid in ids_from(d0, ".json"):
        d = json.load(open(os.path.join(d0, iid + ".json")))
        log = open(os.path.join(d0, iid + ".log")).read() if os.path.exists(os.path.join(d0, iid + ".log")) else ""
        ex = tail_exit(log)
        ok = isinstance(d, list) and ex in (0, 3)   # 3 = detections found
        status("wake", iid, ok, "" if ok else log[-200:])
        if isinstance(d, list):
            for x in d:
                loc = x["detection"]["location"]
                add("wake", iid, x["detector_name"], loc.get("start_line"), contract=loc.get("contract"), message=x["detection"].get("message", ""))


def parse_somo():
    d0 = os.path.join(XR, "somo")
    for iid in ids_from(d0, ".txt"):
        txt = open(os.path.join(d0, iid + ".txt"), errors="replace").read()
        ex = tail_exit(txt)
        if ex == 142:
            status("somo", iid, "timeout", "900 s"); continue
        ok = "ContractFlag." in txt and ex == 0
        status("somo", iid, ok, "" if ok else txt[-200:])
        if "ContractFlag.VULNERABLE" in txt:
            # each insecure path starts at the entry point that taints the modifier's state
            for m in re.finditer(r"Insecure Path: \nEntry Point: [^.\n]*\.([A-Za-z_$][\w$]*)\(", txt):
                add("somo", iid, "bypassable-modifier", function=m.group(1), message="SoMo: modifier bypassable via this entry point")


def parse_smartbugs():
    """SmartBugs result.json files: smartbugs/<tool>/<runid>/<v1|v2|v1_bin|v2_bin>/<input_id>/result.json.
    Several runs may cover the same input (restarts); a successful result is preferred,
    otherwise the failure of the last run in run-id order is kept."""
    best = {}
    for f in sorted(glob.glob(os.path.join(SB, "*", "*", "*", "*", "result.json"))):
        parts = f.split(os.sep)
        tool, ds, iid = parts[-5], parts[-3], parts[-2]
        name = tool + (" [runtime]" if ds.endswith("_bin") else "")
        try:
            d = json.load(open(f))
        except Exception as e:
            d = {"fails": [str(e)], "findings": []}
        ok = not d.get("fails")
        key = (name, iid)
        prev = best.get(key)
        runid = parts[-4]
        if prev is None or (ok and not prev[0]) or (ok == prev[0] and runid > prev[2]):
            best[key] = (ok, d, runid)
    for (name, iid), (ok, d, _) in best.items():
        fl = ";".join(d.get("fails") or [])
        status(name, iid, "ok" if ok else ("timeout" if "TIMEOUT" in fl else "fail"), fl[:200])
        for x in d.get("findings", []):
            add(name, iid, x.get("name", "?"), x.get("line"), x.get("function"), x.get("contract"), x.get("message", "") or "")


if __name__ == "__main__":
    raw_outputs.unpack(target=XR)
    for p in (parse_slither, parse_semgrep, parse_solhint, parse_smartcheck, parse_mythril,
              parse_achecker, parse_aderyn, parse_wake, parse_somo, parse_smartbugs):
        try:
            p()
        except Exception as e:
            print("parser error", p.__name__, e, file=sys.stderr)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "findings.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["tool", "input_id", "rule", "line", "function", "contract", "in_case_code", "message"])
        w.writeheader(); w.writerows(ROWS)
    with open(os.path.join(OUT, "run_status.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["tool", "input_id", "status", "detail"])
        w.writeheader(); w.writerows(STATUS)
    import collections
    print(len(ROWS), "findings;", collections.Counter((s["tool"], s["status"]) for s in STATUS))
