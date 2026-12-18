"""Score every tool on every test case (criteria: README.md, "Evaluation criteria").

Inputs: results/derived/findings.csv and run_status.csv (parse_results.py), annotations.py.
Outputs in results/derived/:
  correspondence.csv  one row per access-control-related finding: exact / partial / none / not assessable
  files.csv           per tool x input: completed or not, contract-level finding, exact, partial
  pairs.csv           per tool x pair: discrimination at contract level, with exact (column `strict`)
                      and with exact or partial (column `relaxed`) correspondence; cause of non-discrimination
"""
import csv, glob, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from annotations import load_cases, RULE_PROP, CASE_DEFECT, CLASS, CLASS_OVERRIDE, PROVENANCE, GENERIC, DEFECT_VARS, DISPUTED

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "results", "derived"); os.makedirs(OUT, exist_ok=True)
EXT = {"slither": "json", "semgrep": "json", "solhint": "json", "smartcheck": "txt", "mythril": "json",
       "achecker": "txt", "aderyn": "json", "wake": "json", "somo": "txt"}

import re
def source_line(iid, n):
    ds = "dlt" if iid.startswith("v1_") else "pairs"
    fs = glob.glob(os.path.join(ROOT, "tool_inputs", ds, iid, "*.sol"))
    lines = open(fs[0]).read().splitlines() if fs else []
    return lines[n - 1] if 0 < n <= len(lines) else ""

def raw_ref(tool, iid):
    if tool in EXT:
        return os.path.relpath(os.path.join(ROOT, "results", "raw", tool, f"{iid}.{EXT[tool]}"), ROOT)
    hits = sorted(glob.glob(os.path.join(ROOT, "results", "raw", "smartbugs", tool, "*", "*", iid, "result.json")))
    return os.path.relpath(hits[-1], ROOT) if hits else ""

# explanations established by inspecting the evaluated rule implementations (source) or outputs (inferred)
NOTES = {
 ("slither", "B21_02"): "tx-origin does not visit modifiers (source)",
 ("slither", "B21_04"): "tx-origin skips conditions that also read msg.sender (source)",
 ("slither", "B11_11"): "arbitrary-send-erc20 needs a data dependency on msg.sender; a guarding equality creates none (source)",
 ("slither", "B5_05"): "arbitrary-send-eth treats a direct ecrecover as a guard, ECDSA.recover not (source)",
 ("semgrep", "B11_09"): "accessible-selfdestruct needs a parameter typed exactly `address` (source)",
 ("semgrep", "B11_11"): "bad-transferfrom needs both from and to among the parameters (source)",
 ("aderyn", "B42_02"): "unprotected-initializer: any require counts as a guard (inferred)",
 ("aderyn", "B42_03"): "unprotected-initializer: scope is functions named *init* (inferred)",
 ("aderyn", "B41_03"): "unprotected-initializer: scope is functions named *init* (inferred)",
 ("aderyn", "B42_04"): "unprotected-initializer: any require counts as a guard (inferred)",
 ("mythril", "B11_01"): "the creator may hand over ownership in the attack sequence (source)",
 ("mythril", "B11_05"): "the creator may hand over ownership in the attack sequence (source)",
 ("achecker", "B11_04"): "a variable never compared with msg.sender is not an AC item (source)",
 ("achecker", "B11_08"): "a variable never compared with msg.sender is not an AC item (source)",
 ("achecker", "B42_01"): "an initialization flag is not a guard in its model (source)",
 ("achecker", "B42_04"): "an initialization flag is not a guard in its model (source)",
 ("achecker", "B43_02"): "an initialization flag is not a guard in its model (source)",
 ("achecker", "B41_02"): "an initialization flag is not a guard in its model (source)",
 ("wake", "B62_01"): "unsafe-delegatecall: a mapping whitelist does not make the target safe (source)",
 ("wake", "B62_02"): "unsafe-delegatecall: a mapping whitelist does not make the target safe (source)",
 ("slither", "B62_01"): "controlled-delegatecall: the whitelist check is not modelled (source)",
 ("slither", "B62_02"): "controlled-delegatecall: the whitelist check is not modelled (source)",
 ("semgrep", "B62_01"): "delegatecall-to-arbitrary-address: taint from a parameter; whitelist checks are not among its pattern-not clauses (source)",
 ("semgrep", "B62_02"): "delegatecall-to-arbitrary-address: taint from a parameter; whitelist checks are not among its pattern-not clauses (source)",
 ("semgrep", "B63_01"): "arbitrary-low-level-call: taint from parameters; whitelist checks are not among its pattern-not clauses (source)",
 ("semgrep", "B63_02"): "arbitrary-low-level-call: taint from parameters; an equality check on the target is not among its pattern-not clauses (source)",
 ("semgrep", "B11_01"): "unrestricted-transferownership matches only a function named transferOwnership (source)",
 ("semgrep", "B11_10"): "uniswap-callback-not-protected matches only Uniswap callback names (source)",
}


def main():
    cases = load_cases()
    F = list(csv.DictReader(open(os.path.join(OUT, "findings.csv"))))
    ST = {(r["tool"], r["input_id"]): r for r in csv.DictReader(open(os.path.join(OUT, "run_status.csv")))}
    tools = sorted(set(t for t, _ in ST))
    tool_props = collections.defaultdict(set)
    for (t, _), p in RULE_PROP.items():
        tool_props[t].add(p)

    # ---------- D2 ----------
    corr = []
    idx = collections.Counter()
    for f in F:
        t = f["tool"].split(" [")[0]
        iid = f["input_id"]
        if iid not in cases or (t, f["rule"]) not in RULE_PROP or f["in_case_code"] == "False":
            continue
        c = cases[iid]; key = c["case"] if c["dataset"] == "pairs" else iid
        d = CASE_DEFECT[key]
        prop = RULE_PROP[(t, f["rule"])]
        fn = (f["function"] or "").split("(")[0]
        unloc = fn == "" and f["line"] == ""
        var_level = False
        if fn == "" and f["line"] and key in DEFECT_VARS:
            src = source_line(iid, int(f["line"]))
            var_level = any(re.search(r"\b" + re.escape(v) + r"\b", src) for v in DEFECT_VARS[key])
        on = fn in c["functions"] or var_level
        at_sink = fn in d["sinks"]
        if prop == GENERIC:
            cat, why = "not assessable", "contract-level class label, no location or mechanism"
        elif unloc and prop in (d["exact"] | d["partial"]):
            cat, why = "partial", f"reports '{prop}' without a location; the property matches but the finding cannot be tied to the defect"
        elif on and prop in d["exact"]:
            where = f"`{fn}`" if fn else f"line {f['line']}, the declaration of the defect variable"
            cat, why = "exact", f"reports '{prop}' at {where}, where the defect is"
        elif on and prop in d["partial"]:
            cat, why = "partial", f"reports '{prop}' at the defect location; related to, but not, the intended defect"
        elif at_sink and prop in (d["exact"] | d["partial"] | {"unguarded ether transfer", "unguarded selfdestruct", "delegatecall to a caller-controlled destination"}):
            cat, why = "partial", f"reports '{prop}' at `{fn}`, the sink reached by the exploit, not at the defect (`{'/'.join(c['functions'])}`)"
        else:
            where = fn or ("no location" if unloc else f"line {f['line']}")
            cat, why = "none", f"reports '{prop}' at {where}; the intended defect is at `{'/'.join(c['functions'])}`"
        idx[(t, iid)] += 1
        corr.append(dict(finding_id=f"{t}|{iid}|{idx[(t, iid)]}", tool=f["tool"], input_id=iid, case=key, kind=c["kind"],
                         leaf=c["leaf"], rule=f["rule"], reported_property=prop,
                         analysis_class=CLASS_OVERRIDE.get((t, prop), CLASS[prop]), provenance=PROVENANCE.get(t, ""),
                         line=f["line"], function=fn, correspondence=cat, rationale=why,
                         ambiguous=d["ambiguous"], raw_output=raw_ref(t, iid), message=f["message"][:160]))
    with open(os.path.join(OUT, "correspondence.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(corr[0])); w.writeheader(); w.writerows(corr)

    # ---------- D1 per file ----------
    by = collections.defaultdict(list)
    for r in corr:
        by[(r["tool"], r["input_id"])].append(r)
    files = []
    for (tool, iid), st in ST.items():
        if iid not in cases:
            continue
        rs = by[(tool, iid)]
        support = "partial" if st["status"] == "partial" else ("full" if st["status"] == "ok" else "")
        run = {"ok": "completed", "partial": "completed", "timeout": "timeout"}.get(st["status"], "failed")
        files.append(dict(tool=tool, input_id=iid, run=run, input_support=support,
                          run_detail=st["detail"][:120],
                          contract_level=int(bool(rs)), exact=int(any(r["correspondence"] == "exact" for r in rs)),
                          partial=int(any(r["correspondence"] == "partial" for r in rs)),
                          rules=";".join(sorted(set(r["rule"] for r in rs)))))
    with open(os.path.join(OUT, "files.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(files[0])); w.writeheader(); w.writerows(files)

    # ---------- D3 + D5 per pair ----------
    fi = {(r["tool"], r["input_id"]): r for r in files}
    def outc(v, s, k):
        a, b = int(v[k]), int(s[k])
        return {(1, 0): "D", (1, 1): "B", (0, 1): "S", (0, 0): "N"}[(a, b)]
    pairs = []
    for tool in tools:
        t = tool.split(" [")[0]
        for cid in sorted(set(c["case"] for c in cases.values() if c["dataset"] == "pairs")):
            v, s = fi.get((tool, cid + "_vul")), fi.get((tool, cid + "_safe"))
            if v is None or s is None:
                continue
            leaf = cases[cid + "_vul"]["leaf"]
            if v["run"] != "completed" or s["run"] != "completed":
                kind = "timeout" if "timeout" in (v["run"], s["run"]) else "failed"
                row = dict(tool=tool, case=cid, leaf=leaf, contract_level="F", strict="F", relaxed="F", cause=f"failure ({kind})",
                           note=(v["run_detail"] or s["run_detail"])[:100], input_support="")
            else:
                vr = dict(v, relaxed=int(v["exact"] or v["partial"])); sr = dict(s, relaxed=int(s["exact"] or s["partial"]))
                row = dict(tool=tool, case=cid, leaf=leaf, contract_level=outc(v, s, "contract_level"),
                           strict=outc(v, s, "exact"), relaxed=outc(vr, sr, "relaxed"), cause="", note="",
                           input_support="full" if v["input_support"] == s["input_support"] == "full" else "partial")
                if row["relaxed"] != "D":
                    d = CASE_DEFECT[cid]
                    if row["input_support"] != "full":
                        row["cause"] = "incomplete analysis"
                        row["note"] = "the tool analysed only part of the vulnerable or safe file; no negative conclusion is drawn"
                        pairs.append(row)
                        continue
                    # design: no rule of the tool reports a property that matches the defect;
                    # implementation: a specific, recorded explanation of the rule's behaviour on this pair;
                    # undetermined: anything else (relevant rule but no established cause, or rules not inspected)
                    row["note"] = NOTES.get((t, cid), "")
                    if row["note"] and "not an AC item" not in row["note"]:
                        row["cause"] = "implementation"
                    elif PROVENANCE.get(t) == "not inspected":
                        row["cause"] = "undetermined"
                    elif tool_props[t] & d["exact"]:
                        row["cause"] = "undetermined"
                        row["note"] = "a rule of the tool reports a matching property, but no evidence establishes why it did not discriminate"
                    else:
                        row["cause"] = "design"
            pairs.append(row)
    for row in pairs:
        if row.get("input_support") == "partial" and row["strict"] != "F" and not row["cause"]:
            row["cause"] = "incomplete analysis"
            row["note"] = "the tool analysed only part of the vulnerable or safe file; outcome reported separately, not in the primary evaluation"
        row["disputed_ground_truth"] = "yes" if row["case"] in DISPUTED else ""
        # primary evaluation: both files analysed completely (no failure, no partial input)
        row["primary"] = "yes" if (row["strict"] != "F" and row.get("input_support") == "full") else ""
    with open(os.path.join(OUT, "pairs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pairs[0])); w.writeheader(); w.writerows(pairs)

    print(len(corr), "annotated findings;", collections.Counter(r["correspondence"] for r in corr), "| pairs", len(pairs))


if __name__ == "__main__":
    main()
