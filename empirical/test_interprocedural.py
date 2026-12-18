"""Thirty manually specified call-resolution cases, using inert state writes."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import ac_ast


def contract(body):
    return "contract Subject { address owner; uint counter; " + body + " }"


def entry(body, modifier=""):
    return "function entry() external " + modifier + " { " + body + " }"


GUARD = "require(msg.sender == owner); "
BUMP = "function bump() internal { ++counter; }"
BASE = "contract Base { address internal owner; uint internal counter; " + BUMP + " } "
OVERRIDE_BASE = (
    "contract Base { address internal owner; uint internal counter; "
    "function bump() internal virtual { ++counter; } "
    "function helper() internal { bump(); } } "
)

# Columns are case, independently specified source, expected call-site/target pairs
# along a state-write witness for Subject.entry, and the expected unresolved reason.
CASES = [
    ("01 local internal", contract(entry(GUARD + "bump();") + BUMP),
     (("bump", "Subject"),), None),
    ("02 private", contract(entry(GUARD + "bump();") + BUMP.replace("internal", "private")),
     (("bump", "Subject"),), None),
    ("03 public predicate helper",
     contract("function isOwner() public view returns(bool) { return msg.sender == owner; }"
              + entry("require(isOwner()); bump();") + BUMP.replace("internal", "public")),
     (("bump", "Subject"),), None),
    ("04 two helpers", contract(entry(GUARD + "helper();") +
                               "function helper() internal { bump(); }" + BUMP),
     (("helper", "Subject"), ("bump", "Subject")), None),
    ("05 recursive helper", contract(entry(GUARD + "bump(2);") +
                                    "function bump(uint n) internal { ++counter; if(n>0) bump(n-1); }"),
     (("bump", "Subject"),), None),
    ("06 before and after the check",
     contract(entry("bump(); " + GUARD + "bump();") + BUMP),
     (("bump", "Subject"),), None),
    ("07 true branch reverts",
     contract(entry("if (msg.sender != owner) revert(); bump();") + BUMP),
     (("bump", "Subject"),), None),
    ("08 false branch reverts",
     contract(entry("if (msg.sender == owner) {} else { revert(); } bump();") + BUMP),
     (("bump", "Subject"),), None),
    ("09 branch without revert",
     contract(entry("if (msg.sender == owner) {} bump();") + BUMP), (), None),
    ("10 modifier delegates check before placeholder",
     contract("function checkOwner() internal view {" + GUARD + "}"
              + "modifier own() { checkOwner(); _; }" + entry("bump();", "own") + BUMP),
     (("bump", "Subject"),), None),
    ("11 modifier after placeholder",
     contract("modifier own() { _; " + GUARD + " }" + entry("bump();", "own") + BUMP),
     (), None),
    ("12 check in another function",
     contract(entry("bump();") + "function other() external {" + GUARD + "}" + BUMP),
     (), None),
    ("13 local variable shadows state",
     contract(entry(GUARD + "bump();") + "function bump() internal { uint counter; ++counter; }"),
     (), None),
    ("14 tuple writes to state",
     contract(entry(GUARD + "bump();") +
              "uint second; function bump() internal { (counter, second)=(1, 2); }"),
     (("bump", "Subject"),), None),
    ("15 inherited bare call", BASE + "contract Subject is Base {" + entry(GUARD + "bump();") + "}",
     (("bump", "Base"),), None),
    ("16 super call", BASE + "contract Subject is Base {" + entry(GUARD + "super.bump();") + "}",
     (("bump", "Base"),), None),
    ("17 explicit base call", BASE + "contract Subject is Base {" + entry(GUARD + "Base.bump();") + "}",
     (("bump", "Base"),), None),
    ("18 inherited modifier",
     BASE + "contract Middle is Base { modifier own() {" + GUARD + " _; } }" +
     "contract Subject is Middle {" + entry("bump();", "own") + "}",
     (("bump", "Base"),), None),
    ("19 virtual dispatch inside inherited body",
     OVERRIDE_BASE + "contract Subject is Base {" + entry(GUARD + "helper();") +
     "function bump() internal override { counter += 2; }}",
     (("helper", "Base"), ("bump", "Subject")), None),
    ("20 diamond and super order",
     OVERRIDE_BASE +
     "contract Left is Base { function bump() internal virtual override { ++counter; }} "
     "contract Right is Base { function bump() internal virtual override { super.bump(); }} "
     "contract Subject is Left, Right {" + entry(GUARD + "bump();") +
     "function bump() internal override(Left, Right) { super.bump(); }}",
     (("bump", "Subject"), ("bump", "Right"), ("bump", "Left")), None),
    ("21 overload separated by arity",
     contract(entry(GUARD + "bump();") + BUMP + "function bump(uint n) internal { counter=n; }"),
     (("bump", "Subject"),), None),
    ("22 same-arity overload in parse-only AST",
     contract(entry(GUARD + "bump(owner);") +
              "function bump(uint x) internal { counter=x; }"
              "function bump(address x) internal { if(x != address(0)) ++counter; }"),
     (), "ambiguous_or_missing_target"),
    ("23 unavailable imported base",
     'import "unavailable.sol"; contract Subject is Base { address owner; IAsset token; '
     'struct Data { uint id; } error Missing();' +
     entry(GUARD + 'Data memory data = Data(1); keccak256(abi.encode(data.id)); '
           'if (data.id != 1) revert Missing(); IAsset(owner).balanceOf(owner); bump();')
     + "}", (), "incomplete_inheritance"),
    ("24 external call through this",
     contract(entry(GUARD + "this.bump();") + BUMP.replace("internal", "external")),
     (), None),
    ("25 external call to another object",
     "contract Other { function bump() external {} } " +
     contract(entry(GUARD + "other.bump();") + "Other other;" + BUMP), (), None),
    ("26 local function pointer shadows direct name",
     contract("function entry(function() internal bump) internal {" + GUARD + "bump(); }" + BUMP),
     (), None),
    ("27 call after unconditional return",
     contract(entry(GUARD + "return; bump();") + BUMP), (), None),
    ("28 inherited helper reaches private base helper",
     "contract Base { address internal owner; uint private counter; "
     "function bump() internal { writeCounter(); } "
     "function writeCounter() private { ++counter; } } " +
     "contract Subject is Base {" + entry(GUARD + "bump();") + "}",
     (("bump", "Base"), ("writeCounter", "Base")), None),
    ("29 explicit base bypasses the override",
     OVERRIDE_BASE + "contract Subject is Base {" + entry(GUARD + "Base.bump();") +
     "function bump() internal override { }}",
     (("bump", "Base"),), None),
    ("30 inherited modifier overridden without a check",
     BASE + "contract Middle is Base { modifier own() virtual {" + GUARD + " _; } }" +
     "contract Subject is Middle { modifier own() override { _; }" +
     entry("bump();", "own") + "}", (), None),
    ("31 abstract hook without a concrete implementation",
     "abstract contract Subject { address owner; " + entry(GUARD + "bump();")
     + "function bump() internal virtual; }", (), "abstract_target"),
]


class InterproceduralTests(unittest.TestCase):
    def test_manually_specified_call_paths(self):
        compilers = ac_ast.compilers()
        self.assertEqual(len(CASES), 31)
        for label, source, expected_path, expected_reason in CASES:
            with self.subTest(case=label):
                payload = ("pragma solidity ^0.8.20; " + source).encode()
                tree, compiler = ac_ast.parse(payload, compilers)
                self.assertIsNotNone(tree, compiler)
                features = ac_ast.analyze(tree, payload)
                rows = {row[0]: row for row in features["nodes"]}
                actual_paths, reasons, entry_count = [], [], 0
                for item in features["interprocedural"]:
                    if rows[item["contract"]][6]["name"] != "Subject":
                        continue
                    calls = {call["call"]: call for call in item["calls"]}
                    ops = {site["node"]: site for site in item["operations"]}
                    for guard_entry in item["entries_after_candidate_guard"]:
                        start = calls[guard_entry["call"]]
                        if rows[start["function"]][6].get("name") != "entry":
                            continue
                        entry_count += 1
                        reasons.extend(calls[uid]["reason"] for uid in guard_entry["unresolved_calls"])
                        if label.startswith("03"):
                            self.assertTrue(guard_entry["preceding_guards"][0]["predicate_call_chain"])
                        if label.startswith("10"):
                            self.assertTrue(guard_entry["preceding_guards"][0]["guard_call_chain"])
                        for witness in guard_entry["operation_paths"]:
                            if ops[witness["site"]]["kind"] != "state_write":
                                continue
                            path = []
                            for call_id in witness["call_chain"]:
                                call = calls[call_id]
                                target = rows[call["target"]]
                                contract_id = target[7]["ContractDefinition"]
                                path.append((call["name"], rows[contract_id][6]["name"]))
                            actual_paths.append(tuple(path))
                self.assertEqual(actual_paths, [expected_path] if expected_path else [])
                self.assertEqual(reasons, [expected_reason] if expected_reason else [])
                if label.startswith("06"):
                    self.assertEqual(entry_count, 1)

                # Independently check that each hand-written example is valid Solidity.
                compiled = subprocess.run(
                    [compiler["command"][0], "--ast-compact-json", "-"],
                    input=payload, capture_output=True, timeout=15,
                )
                if label.startswith("23"):
                    self.assertNotEqual(compiled.returncode, 0)
                    self.assertIn(b"unavailable.sol", compiled.stderr)
                    continue
                self.assertEqual(compiled.returncode, 0, compiled.stderr.decode())
                if label.startswith("22"):
                    output = compiled.stdout.decode()
                    header = ac_ast.COMPACT_HEADER.search(output)
                    self.assertIsNotNone(header)
                    typed_ast, _ = json.JSONDecoder().raw_decode(output[header.end():])
                    typed = ac_ast.analyze(typed_ast, payload)
                    evidence, = typed["interprocedural"]
                    entry, = evidence["entries_after_candidate_guard"]
                    witness, = entry["operation_paths"]
                    self.assertEqual(len(witness["call_chain"]), 1)
                    self.assertEqual(entry["unresolved_calls"], [])
                    calls = {call["call"]: call for call in evidence["calls"]}
                    nodes = {row[0]: row for row in typed["nodes"]}
                    fn_id = calls[entry["call"]]["target"]
                    raw_function = next(
                        node for node in ac_ast.walk(typed_ast) if node["id"] == fn_id
                    )
                    self.assertEqual(ac_ast.parameter_signature(raw_function), ("address",))
                    self.assertEqual(nodes[fn_id][6]["name"], "bump")
                    direct = ac_ast.direct_features({"main": typed_ast}, {"main": payload},
                                                     {"main"})["main"]
                    direct_pairs = [pair for pair in direct["pairs"]
                                    if pair[0] == "runtime" and "state_write" in pair[6]]
                    pair, = direct_pairs
                    self.assertEqual(pair[4], ac_ast.mask_set(ac_ast.OTHER))
                    self.assertEqual(pair[5], [])


    def test_imported_interface_names_from_archived_unit(self):
        tree = {"nodes": [
            {"nodeType": "ImportDirective", "file": "./interfaces/Meta.sol"},
            {"nodeType": "ImportDirective", "file": "openzeppelin/token/IERC20.sol",
             "symbolAliases": [{"foreign": {"name": "IERC20"}, "local": "Token"}]},
            {"nodeType": "ImportDirective", "file": "openzeppelin/token/IERC20.sol",
             "unitAlias": "External"},
        ]}
        payload = {
            "settings": {"remappings": ["openzeppelin/=lib/oz/"]},
            "sources": {
                "src/interfaces/Meta.sol": {"content": "interface Metadata {}"},
                "lib/oz/token/IERC20.sol": {"content": "interface IERC20 {}"},
            },
        }
        with patch.object(ac_ast, "local_compilation_input", return_value=payload):
            names = ac_ast.imported_interface_names(tree, "unit/extracted_contracts/src/User.sol", Path("."))
        self.assertEqual(names, {"Metadata", "Token"})


    def test_direct_observations(self):
        src = b"""pragma solidity ^0.8.20;
        contract Base {
            address owner;
            uint n;
            function change(uint x) public virtual { n = x; }
            function write() internal { n = 2; }
            fallback() external payable { write(); }
            receive() external payable { write(); }
        }
        contract Subject is Base {
            modifier gated() { if (msg.sender == owner) { _; } }
            constructor() { writeDuringConstruction(); }
            function writeDuringConstruction() internal { n = 9; }
            function change(uint x) public override { n = x + 1; }
            function composed(bool branch) external {
                if (branch) { require(msg.sender == owner); write(); }
                else { write(); }
            }
            function earlyStop() external { return; write(); }
            function viaModifier() external gated { write(); }
            function rejectThenContinue() external { if (msg.sender != owner) revert(); write(); }
            function rejectElse() external { if (msg.sender != owner) revert(); else write(); }
        }"""
        compiler = ac_ast.compilers()
        tree, status = ac_ast.parse(src, compiler)
        self.assertIsNotNone(tree, status)
        result = ac_ast.direct_features({"main": tree}, {"main": src}, {"main"})["main"]
        nodes = {n["id"]: n for n in ac_ast.walk(tree)}
        subject = next(n["id"] for n in nodes.values() if
                       n["nodeType"] == "ContractDefinition" and n["name"] == "Subject")
        pairs = [(phase, nodes[entry], nodes[site], ac_ast.label(mask, 7))
                 for phase, context, entry, site, mask, _, _, _ in result["pairs"]
                 if context == subject]
        by_entry = {}
        for phase, root, site, classification in pairs:
            by_entry.setdefault((phase, root.get("name") or root.get("kind")), []).append(
                (site, classification))
        self.assertEqual(len(by_entry["runtime", "change"]), 1)
        self.assertEqual(by_entry["runtime", "composed"][0][1], "mixed")
        self.assertNotIn(("runtime", "earlyStop"), by_entry)
        for name in ("viaModifier", "rejectThenContinue", "rejectElse"):
            self.assertEqual(by_entry["runtime", name][0][1], "guarded_only")
        self.assertIn(("runtime", "fallback"), by_entry)
        self.assertIn(("runtime", "receive"), by_entry)
        construction = by_entry["constructor", "constructor"][0][0]["id"]
        self.assertFalse(any(site["id"] == construction for phase, _, site, _ in pairs
                             if phase == "runtime"))

    def test_local_modifier_with_unavailable_base(self):
        src = b"""pragma solidity ^0.8.20;
        contract Subject is Unavailable {
          address owner; uint n;
          modifier local() { require(msg.sender == owner); _; }
          function entry() external local { n = 1; }
        }"""
        tree, status = ac_ast.parse(src, ac_ast.compilers())
        self.assertIsNotNone(tree, status)
        result = ac_ast.direct_features({"main": tree}, {"main": src}, {"main"})["main"]
        pair, = result["pairs"]
        self.assertEqual(ac_ast.label(pair[4], 7), "guarded_only")
        self.assertEqual(pair[5], [])


    def test_legacy_abstract_runtime_population(self):
        compiler = ac_ast.compilers().get((0, 4, 26))
        if not compiler:
            self.skipTest("solc 0.4.26 is unavailable")
        source = b"""pragma solidity 0.4.26;
          contract Base {
              uint counter;
              function Base() public { counter = 1; }
              function () public payable { counter = 2; }
              function missing() public;
          }
          contract Subject is Base { function missing() public {} }
        """
        tree, status = ac_ast.parse(source, {(0, 4, 26): compiler}, "0.4.26")
        self.assertIsNotNone(tree, status)
        result = ac_ast.direct_features({"main": tree}, {"main": source}, {"main"})["main"]
        nodes = {n["id"]: n for n in ac_ast.walk(tree)}
        runtime = {nodes[row[1]]["name"] for row in result["pairs"] if row[0] == "runtime"}
        constructor = {nodes[row[1]]["name"] for row in result["pairs"] if row[0] == "constructor"}
        self.assertEqual(runtime, {"Subject"})
        self.assertEqual(constructor, {"Base"})


if __name__ == "__main__":
    unittest.main()
