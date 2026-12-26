"""Build the tool inputs (run `forge build` and `FOUNDRY_PROFILE=dlt forge build` in benchmark/ first): one directory per contract file, source flattened (OZ inlined),
file named after the main contract (for SmartBugs --main), plus deployment (.hex)
and runtime (.rt.hex) bytecode from the forge artifacts (EVM paris, optimizer off)."""
import csv, glob, hashlib, json, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "benchmark")
OUT = os.path.join(ROOT, "tool_inputs")

def flatten(path, profile):
    env = dict(os.environ, FOUNDRY_PROFILE=profile)
    r = subprocess.run(["forge", "flatten", os.path.relpath(path, BENCH)], cwd=BENCH, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout

def artifact(profile, path, contract):
    fn = os.path.basename(path)
    p = os.path.join(BENCH, "out", "pairs" if profile == "default" else profile, fn, contract + ".json")
    if not os.path.exists(p):
        return None, None
    a = json.load(open(p))
    return a["bytecode"]["object"], a["deployedBytecode"]["object"]

def emit(dataset, cid, path, main, profile):
    """Write the input files, or (CHECK mode) verify existing ones against the
    current sources and artifacts (bytecode compared without the solc metadata). Existing files are never silently kept: a
    differing file is reported and, outside CHECK mode, rewritten."""
    d = os.path.join(OUT, dataset, cid)
    os.makedirs(d, exist_ok=True)
    src = open(os.path.join(ROOT, path)).read()
    path = os.path.join(ROOT, path)
    if "import " in src:
        src = flatten(path, profile)
    c, r = artifact(profile, path, main)
    os.makedirs(os.path.join(OUT, dataset + "_bin", cid), exist_ok=True)
    wanted = {os.path.join(d, main + ".sol"): src}
    if c:
        wanted[os.path.join(OUT, dataset + "_bin", cid, main + ".hex")] = c.removeprefix("0x")
        wanted[os.path.join(OUT, dataset + "_bin", cid, main + ".rt.hex")] = r.removeprefix("0x")
    for fp, content in wanted.items():
        if os.path.exists(fp) and same(open(fp).read(), content, fp.endswith(".hex")):
            continue
        if os.path.exists(fp):
            MISMATCH.append(os.path.relpath(fp, ROOT))
        if not CHECK:
            open(fp, "w").write(content)
    return bool(c)

def strip_metadata(hexcode):
    """Remove the CBOR metadata appended by solc (its length is in the last two bytes).
    The metadata hashes the source paths, so it changes when files are moved."""
    h = hexcode.strip()
    try:
        n = int(h[-4:], 16)
    except ValueError:
        return h
    return h[:-(2 * n + 4)] if 0 < 2 * n + 4 <= len(h) else h

PATH_COMMENT = re.compile(r"^// src/(v1|v2|dlt|pairs)/", re.M)

def same(old, new, is_hex):
    """Equal, ignoring what depends only on file locations: the solc metadata in
    bytecode and the source-path comments that `forge flatten` writes. The inputs
    were built when the folders were named src/v1 (DLT) and src/v2 (pairs)."""
    if is_hex:
        return strip_metadata(old) == strip_metadata(new)
    return PATH_COMMENT.sub("// src/", old) == PATH_COMMENT.sub("// src/", new)

def selectors():
    """The 4-byte selectors of the functions of every pair input, used by evaluation/score.py. Always written from the artifacts."""
    rows = set()
    for art in glob.glob(os.path.join(BENCH, "out", "pairs", "*.sol", "*.json")):
        cid = os.path.basename(os.path.dirname(art))[:-4]
        if re.fullmatch(r"B\d+_\d+_\w+", cid):
            for sig, sel in (json.load(open(art)).get("methodIdentifiers") or {}).items():
                rows.add((cid, sel, sig.split("(")[0]))
    return [("input_id", "selector", "function"), *sorted(rows)]

CHECK = "--check" in sys.argv
MISMATCH = []

MAIN_V1 = {
 "delegatecall/arbitrary_to.sol": "Example", "delegatecall/forward_msg_data.sol": "Proxy",
 "gas/dos_gas.sol": "Example", "initialization/re_inherit.sol": "Derived",
 "initialization/re_initialized.sol": "Example", "initialization/uninitialized.sol": "Example",
 "initialization/wrong_constructor.sol": "MyContract", "misapplied/incorrect_guard.sol": "Example",
 "misapplied/missing_revert.sol": "Example", "missing/missing_guard.sol": "Example",
 "signature/replay.sol": "Example", "tx_origin/tx_as_sender.sol": "Example",
 "tx_origin/tx_authorization.sol": "Example", "visibility/function_visibility.sol": "Example",
 "visibility/variable_visibility.sol": "SecretStore",
}
MAIN_OVERRIDE = {}

if __name__ == "__main__":
    rows = []
    for rel, main in MAIN_V1.items():
        cid = "v1_" + os.path.basename(rel)[:-4]
        ok = emit("dlt", cid, "benchmark/src/dlt/" + rel, main, "dlt")
        rows.append(("dlt", cid, "vul", main, "benchmark/src/dlt/" + rel, ok))
    for m in csv.DictReader(open(os.path.join(BENCH, "manifest.csv"))):
        main = MAIN_OVERRIDE.get(m["case_id"], m["contract"])
        for kind in ("vul", "safe"):
            cid = f'{m["case_id"]}_{kind}'
            ok = emit("pairs", cid, "benchmark/" + m[kind + "_file"], main, "default")
            rows.append(("pairs", cid, kind, main, "benchmark/" + m[kind + "_file"], ok))
        if m.get("shared_file"):  # compositional case: the contract shared by both systems is a separate input
            src = open(os.path.join(BENCH, m["shared_file"])).read()
            smain = re.search(r"^contract\s+(\w+)", src, re.M).group(1)
            cid = f'{m["case_id"]}_proxy'
            ok = emit("pairs", cid, "benchmark/" + m["shared_file"], smain, "default")
            rows.append(("pairs", cid, "shared", smain, "benchmark/" + m["shared_file"], ok))
    sel, sel_file = selectors(), os.path.join(OUT, "selectors.csv")
    if CHECK:
        if [tuple(r) for r in csv.reader(open(sel_file))] != sel:
            MISMATCH.append("tool_inputs/selectors.csv")
        print(len(rows), "inputs;", len(MISMATCH), "files differ from the current sources and artifacts")
        for m in MISMATCH:
            print("  differs:", m)
        sys.exit(1 if MISMATCH else 0)
    with open(os.path.join(OUT, "inputs.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["dataset", "input_id", "kind", "main_contract", "source", "has_bytecode"]); w.writerows(rows)
    with open(sel_file, "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(sel)
    # full SHA-256 of every analysed file, for the replication package
    with open(os.path.join(OUT, "inputs_sha256.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["file", "sha256"])
        for dp, _, fs in sorted(os.walk(OUT)):
            for fn in sorted(fs):
                if fn.endswith((".sol", ".hex")):
                    fp = os.path.join(dp, fn)
                    w.writerow([os.path.relpath(fp, OUT), hashlib.sha256(open(fp, "rb").read()).hexdigest()])
    print(len(rows), "inputs;", sum(1 for r in rows if not r[5]), "without bytecode;",
          len(MISMATCH), "files differing from current sources/artifacts" + (" (not rewritten: --check)" if CHECK else " (rewritten)"))
    for m in MISMATCH:
        print("  differs:", m)
