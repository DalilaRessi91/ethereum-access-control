"""Recover the responses Groq rejected as invalid JSON (code json_validate_failed).

Groq returns the rejected text in error.failed_generation. In every rejected response seen so far the
cause is the same: the model quotes Solidity code containing double quotes (e.g. `call{value: x}("")`)
inside a JSON string without escaping them.

Repair rules (syntactic only; the words of the response are never changed):
  R1 inside a JSON string, a double quote that is not followed (after optional whitespace) by one of
     , } ] :  cannot close the string, so it is escaped;
  R2 outside strings, a literal backslash-n or backslash-t (the two characters) is read as a line
     break or tab, i.e. as whitespace;
  R3 closing brackets after the end of the top-level object are removed.
A repair is accepted only if
  1. the result parses as JSON with a "findings" list of objects with the expected keys, and
  2. undoing the recorded edits gives back exactly the rejected text.
Responses that need anything else (for example a whole section escaped twice, or a truncated text)
stay unrecovered.

Output: results/raw/llm/<model>/<input_id>__r<run>.repaired.json, next to the error file. Valid responses and the
rejected originals are never modified.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(os.path.dirname(HERE), "results", "raw", "llm")
KEYS = {"function", "line", "title", "description", "access_control"}


def repair(text):
    """Return (repaired text, edits). Each edit is (rule, position in the original, text removed, text added)."""
    out, edits, i, n, in_str, depth, ended = [], [], 0, len(text), False, 0, False
    while i < n:
        c = text[i]
        if in_str:
            if c == '\\':  # existing escape: copy it and the escaped character
                out.append(text[i:i + 2]); i += 2
                continue
            if c == '"':
                j = i + 1
                while j < n and text[j] in ' \t\r\n':
                    j += 1
                if j >= n or text[j] in ',}]:':
                    in_str = False; out.append(c)
                else:
                    edits.append(('R1', i, '', '\\')); out.append('\\"')
                i += 1
                continue
            out.append(c); i += 1
            continue
        if c == '\\' and text[i + 1:i + 2] in ('n', 't'):
            edits.append(('R2', i, text[i:i + 2], ' ')); out.append(' '); i += 2
            continue
        if c in '}]' and ended:
            edits.append(('R3', i, c, '')); i += 1
            continue
        if c == '"':
            in_str = True
        elif c in '{[':
            depth += 1
        elif c in '}]':
            depth -= 1
            ended = depth == 0
        out.append(c); i += 1
    return ''.join(out), edits


def undo(fixed, edits, text):
    """Rebuild the original from the repaired text and the edits; used to verify the repair."""
    res, k, pos = [], 0, 0  # walk the original, consuming the repaired text
    for rule, at, removed, added in edits:
        seg = text[pos:at]
        if fixed[k:k + len(seg)] != seg:
            return None
        res.append(seg); k += len(seg)
        if fixed[k:k + len(added)] != added:
            return None
        k += len(added); res.append(removed); pos = at + len(removed)
    seg = text[pos:]
    if fixed[k:] != seg:
        return None
    res.append(seg)
    return ''.join(res)


def valid(obj):
    f = obj.get("findings") if isinstance(obj, dict) else None
    return isinstance(f, list) and all(isinstance(x, dict) and KEYS <= set(x) for x in f)


def main():
    models = sys.argv[1:] or [os.path.basename(d) for d in glob.glob(os.path.join(RAW, "*")) if "ollama" not in d]
    for m in models:
        ok = bad = 0
        for ef in sorted(glob.glob(os.path.join(RAW, m, "*.error.json"))):
            d = json.load(open(ef))
            err = (d.get("error") or {}).get("error", {})
            if err.get("code") != "json_validate_failed" or not err.get("failed_generation"):
                continue
            text = err["failed_generation"]
            fixed, edits = repair(text)
            try:
                obj = json.loads(fixed)
            except ValueError as e:
                obj, why = None, f"still invalid: {e}"
            else:
                why = "" if valid(obj) else "parses, but not the expected schema"
            if obj is not None and not why and undo(fixed, edits, text) != text:
                why = "the edits do not account for every difference"
            if why:
                bad += 1
                print(f"  not recovered {os.path.basename(ef)}: {why[:90]}")
                continue
            ok += 1
            out = ef.replace(".error.json", ".repaired.json")
            json.dump(dict(input_id=d.get("input_id"), run=d.get("run"), model=d.get("model"),
                           source="failed_generation of a response rejected by Groq as invalid JSON",
                           repair={r: sum(1 for e in edits if e[0] == r) for r in ("R1", "R2", "R3")},
                           rejected_text=text, findings=obj["findings"]), open(out, "w"), indent=1)
        print(f"{m}: {ok} recovered, {bad} not recovered")


if __name__ == "__main__":
    main()
