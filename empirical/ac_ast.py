"""Solidity source-file characterization. Run from any directory with Python 3."""
import argparse
import ast
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import posixpath
import re
import shutil
import sqlite3
import subprocess
import time
from urllib.parse import quote
from urllib.request import urlopen
import zlib

ROOT = Path(__file__).resolve().parents[1]
# Paths adapted to this repository (the only change from the analyzed revision, SHA-256 2be05b7a...):
# reference/data-finder.py and reference/sol_file_list.txt come from the DLT replication repository,
# reference/build_detection.py provides the construct tokenizer.
ARTIFACT = Path(__file__).resolve().parent / "reference"
LIST = ARTIFACT / "sol_file_list.txt"
REFERENCE = ARTIFACT / "build_detection.py"
REVISION = "ec612458a66d1228180cb2c8a3dc923fb546e0c7"
UPSTREAM = f"https://huggingface.co/datasets/Zellic/smart-contract-fiesta/resolve/{REVISION}/"
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
COMPACT_HEADER = re.compile(r"^======= <stdin> =======\s*", re.M)
COMMENTS = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:(?:\\.)|[^"\\])*"|\'(?:(?:\\.)|[^\'\\])*\'', re.S)
CONTEXT = {"ContractDefinition", "FunctionDefinition", "ModifierDefinition"}
ORGANIZATION = CONTEXT | {"ModifierInvocation", "InheritanceSpecifier", "ImportDirective",
                          "ErrorDefinition", "RevertStatement", "FunctionCall", "Conditional",
                          "IfStatement", "IndexAccess", "BinaryOperation", "UnaryOperation"}
OZ_NAMES = set("""Ownable Ownable2Step AccessControl IAccessControl AccessControlCrossChain
AccessControlEnumerable IAccessControlEnumerable AccessControlDefaultAdminRules
IAccessControlDefaultAdminRules AccessManager IAccessManager AccessManaged IAccessManaged
IAuthority AuthorityUtils""".split())
STRUCTURAL_SUBTREES = {"ModifierInvocation", "InheritanceSpecifier", "FunctionCall",
                       "FunctionCallOptions", "RevertStatement", "ImportDirective",
                       "BinaryOperation", "UnaryOperation", "IndexAccess", "MemberAccess",
                       "Assignment"}
ADDITIONAL_CONSTRUCTS = {"FunctionCall", "FunctionCallOptions", "ModifierInvocation",
                         "ModifierDefinition", "InheritanceSpecifier", "ImportDirective",
                         "WhileStatement", "DoWhileStatement", "ForStatement", "YulForLoop",
                         "ErrorDefinition", "RevertStatement", "VariableDeclaration",
                         "IndexAccess", "Conditional"}


def legacy_regex():
    """Load the original feature functions without importing plotting dependencies."""
    source = (ARTIFACT / "data-finder.py").read_text()
    tree = ast.parse(source)
    chosen = {"sender_checks", "count_checks", "strip_comments_and_strings", "findACContractOPZ"}
    tree.body = [
        item for item in tree.body
        if (isinstance(item, ast.FunctionDef) and item.name in chosen)
        or (isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name)
            and item.targets[0].id.endswith("_REGEX"))
    ]
    namespace = {"re": re}
    exec(compile(tree, "data-finder.py", "exec"), namespace)
    return namespace


def reference_constructs():
    """Load the reference tokenizer without its probe paths, imports or CLI."""
    names = {"CONSTRUCT_NODES", "GLOBALS", "BUILTIN_MEMBERS", "BUILTIN_FUNCS",
             "classify_number", "_add_number_token", "tokens_of"}
    tree = ast.parse(REFERENCE.read_text())
    tree.body = [
        item for item in tree.body
        if (isinstance(item, ast.FunctionDef) and item.name in names)
        or (isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name)
            and item.targets[0].id in names)
    ]
    namespace = {"re": re}
    exec(compile(tree, str(REFERENCE), "exec"), namespace)
    return namespace["tokens_of"]


def construct_tokens(tree, source, tokenize):
    tokens = set()
    tokenize(tree, tokens, source)
    for node in walk(tree):
        kind = node["nodeType"]
        if kind in ADDITIONAL_CONSTRUCTS:
            tokens.add(f"node:{kind}")
        if kind in {"FunctionDefinition", "ModifierDefinition", "VariableDeclaration"}:
            if visibility := node.get("visibility"):
                tokens.add(f"visibility:{kind}:{visibility}")
            if node.get("isConstructor"):
                tokens.add("fnkind:constructor")
            if kind == "FunctionDefinition" and node.get("kind"):
                tokens.add(f"fnkind:{node['kind']}")
            if kind == "FunctionDefinition" and node.get("name") in {"initialize", "reinitialize"}:
                tokens.add(f"name:{kind}:{node['name']}")
            if kind == "VariableDeclaration" and node.get("value") is not None:
                tokens.add("declaration:initializer")
        if kind in {"ModifierInvocation", "ModifierDefinition"}:
            name = node.get("name") if kind == "ModifierDefinition" else callee(node.get("modifierName"))
            if name in {"initializer", "reinitializer", "onlyInitializing"}:
                tokens.add(f"name:{kind}:{name}")
        if kind == "FunctionCall":
            expression = node["expression"]
            tokens.add(f"callee_form:{expression['nodeType']}")
        if kind == "Assignment" and node.get("operator"):
            tokens.add(f"assignment:{node['operator']}")
    return sorted(tokens)


def remote(path):
    with urlopen(UPSTREAM + quote(path), timeout=20) as response:
        return response.read()


@lru_cache(maxsize=32)
def standard_json(path):
    return json.loads(remote(path))["sources"]


def get_source(cohort, path, local):
    if cohort == "DLT":
        return (ARTIFACT / path).read_bytes(), None
    if local is not None:
        return (local / path).read_bytes(), None
    unit, separator, source_key = path.partition("/extracted_contracts/")
    if separator:
        entries = standard_json(unit + "/contract.json")
        keys = [key for key in entries if key.replace("\n", "") == source_key]
        if len(keys) != 1:
            raise ValueError(f"Expected one Standard JSON source key, found {len(keys)}")
        return entries[keys[0]]["content"].encode("utf-8"), unit + "/contract.json"
    return remote(path), path


@lru_cache(maxsize=256)
def original_compiler(path, local):
    metadata = "/".join(path.split("/")[:3]) + "/metadata.json"
    try:
        payload = remote(metadata) if local is None else (local / metadata).read_bytes()
        value = json.loads(payload).get("CompilerVersion")
        has_version = isinstance(value, str) and bool(value)
        return {"metadata_path": metadata, "original_version": value if has_version else None,
                "metadata_status": "available" if has_version else "version_missing"}
    except (OSError, ValueError, AttributeError) as error:
        return {"metadata_path": metadata, "metadata_status": "metadata_unavailable",
                "metadata_detail": str(error)}


@lru_cache(maxsize=24)
def local_compilation_input(path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError):
        return {}


def imported_interface_names(tree, path, local):
    """Read interface declarations from the original local Standard JSON input."""
    unit, separator, source_key = path.partition("/extracted_contracts/")
    if local is None or not separator:
        return set()
    imports = [node for node in tree.get("nodes", []) if node["nodeType"] == "ImportDirective"]
    if not imports:
        return set()
    source_input = local_compilation_input(local / unit / "contract.json")
    sources = source_input.get("sources", {})
    remappings = [item.split("=", 1) for item in source_input.get("settings", {}).get("remappings", [])
                  if "=" in item and ":" not in item.split("=", 1)[0]]
    found = set()
    for node in imports:
        if node.get("unitAlias"):
            continue
        name = node["file"]
        if name.startswith("."):
            name = posixpath.normpath(posixpath.join(posixpath.dirname(source_key), name))
        matches = [(prefix, target) for prefix, target in remappings if name.startswith(prefix)]
        if matches:
            longest = max(len(prefix) for prefix, _ in matches)
            resolved = {target + name[len(prefix):] for prefix, target in matches
                        if len(prefix) == longest}
            if len(resolved) != 1:
                continue
            name = resolved.pop()
        content = sources.get(name, {}).get("content")
        if not isinstance(content, str):
            continue
        declarations = set(re.findall(r"\binterface\s+([A-Za-z_$][\w$]*)\s*(?:is\b|\{)",
                                      COMMENTS.sub(" ", content)))
        aliases = node.get("symbolAliases") or []
        if aliases:
            found.update(symbol.get("local") or symbol["foreign"]["name"] for symbol in aliases
                         if symbol["foreign"].get("name") in declarations)
        else:
            found.update(declarations)
    return found


def compilers():
    installed = {}
    for path in sorted((Path.home() / ".solc-select/artifacts").glob("solc-*/solc-*")):
        if VERSION.search(path.name) and path.is_file():
            installed[tuple(map(int, VERSION.search(path.name).groups()))] = str(path)
    system = shutil.which("solc")
    if system:
        version = subprocess.check_output([system, "--version"], text=True)
        installed[tuple(map(int, VERSION.search(version).groups()))] = system
    return installed


@lru_cache(maxsize=None)
def compiler_info(binary):
    version = subprocess.check_output([binary, "--version"], text=True, timeout=10).strip()
    help_text = subprocess.run([binary, "--help"], capture_output=True,
                               text=True, timeout=10).stdout
    if "--ast-compact-json" not in help_text:
        return version, None
    flags = ["--ast-compact-json"]
    if "--stop-after" in help_text:
        flags += ["--stop-after", "parsing"]
    return version, flags + ["-"]


def parse(source, installed, original_version=None):
    cleaned = COMMENTS.sub(" ", source.decode("utf-8"))
    pragmas = re.findall(r"\bpragma\s+solidity\s+([^;]+);", cleaned)
    mentions = [tuple(map(int, m.groups())) for p in pragmas for m in VERSION.finditer(p)]
    latest_by_minor = {}
    for version in sorted(installed):
        latest_by_minor[version[:2]] = version
    # Solc itself checks the pragma. Try explicitly mentioned versions plus
    # the latest installed patch of each minor, favoring explicit minor lines.
    candidates = set(latest_by_minor.values()) | (set(mentions) & installed.keys())
    lines = {v[:2] for v in mentions}
    candidates = sorted(candidates, key=lambda v: (v[:2] in lines, v), reverse=True)
    original_match = VERSION.search(original_version or "")
    original = tuple(map(int, original_match.groups())) if original_match else None
    if original in installed:
        candidates = [original, *(v for v in candidates if v != original)]
    attempts = []
    for version in candidates:
        binary = installed[version]
        try:
            build, flags = compiler_info(binary)
            if flags is None:
                continue
            command = [binary, *flags]
            run = subprocess.run(command, input=source, cwd=Path(__file__).parent,
                                 capture_output=True, timeout=15)
        except subprocess.TimeoutExpired:
            attempts.append({"version": version, "status": "timeout"})
            continue
        except (OSError, subprocess.CalledProcessError) as error:
            attempts.append({"version": version, "status": "compiler_error", "detail": str(error)})
            continue
        stderr = run.stderr.decode(errors="replace")
        if run.returncode:
            if "requires different compiler version" in stderr:
                attempts.append({"version": version, "status": "pragma_rejected"})
                continue
            status = "compiler_crash" if run.returncode < 0 else (
                "unresolved_import" if re.search(r"Source .*not found|File not found", stderr)
                else "compiler_diagnostic")
            attempts.append({"version": version, "status": status, "detail": stderr[:2000]})
            continue
        output = run.stdout.decode()
        boundary = COMPACT_HEADER.search(output)
        if boundary:
            try:
                tree, _ = json.JSONDecoder().raw_decode(output[boundary.end():])
                return tree, {"build": build, "command": command, "pragmas": pragmas,
                              "mode": "parse_only" if "--stop-after" in flags else "legacy_ast_cli",
                              "selection": "original_version" if version == original else "fallback",
                              "selected_version": ".".join(map(str, version)),
                              "original_build_matches": (
                                  original_version.removeprefix("v") in build
                                  if original_version else None),
                              "attempts": attempts}
            except ValueError:
                pass
        attempts.append({"version": version, "status": "unexpected_ast_output"})
    kinds = {item["status"] for item in attempts}
    status = next((name for name in ("unresolved_import", "compiler_diagnostic", "timeout",
                                    "compiler_crash", "compiler_error", "unexpected_ast_output")
                   if name in kinds), "unsupported_compiler")
    return None, {"status": status, "pragmas": pragmas, "attempts": attempts}


def children(node):
    for field, value in node.items():
        values = enumerate(value) if isinstance(value, list) else [(None, value)]
        for index, child in values:
            if isinstance(child, dict) and "nodeType" in child:
                yield field, index, child


def walk(node):
    yield node
    for _, _, child in children(node):
        yield from walk(child)


def callee(node):
    if not node:
        return None
    return node.get("name") or node.get("memberName") or node.get("namePath")


def caller(node):
    kind = node["nodeType"]
    if kind == "MemberAccess":
        key = (node.get("expression", {}).get("name"), node.get("memberName"))
        return {("msg", "sender"): "msg.sender", ("tx", "origin"): "tx.origin",
                ("msg", "sig"): "msg.sig"}.get(key)
    if kind == "FunctionCall" and callee(node.get("expression")) == "_msgSender":
        return "_msgSender_name_only"
    return None


def written_locals(target):
    """Names written by a simple or tuple lvalue."""
    kind = target["nodeType"]
    if kind == "Identifier":
        yield target["name"]
    elif kind == "TupleExpression":
        for _, _, item in children(target):
            yield from written_locals(item)


def local_sender_uses(scope_node):
    """Lexical bindings for unmodified address locals initialized by msg.sender."""
    body = scope_node.get("body")
    if body is None:
        return {}
    declarations = Counter()
    writes = set()
    candidates = {}
    for node in walk(scope_node):
        kind = node["nodeType"]
        if kind == "InlineAssembly":
            return {}
        if kind == "VariableDeclaration":
            declarations[node.get("name")] += 1
        elif kind == "VariableDeclarationStatement":
            declared = node.get("declarations", [])
            initial = node.get("initialValue")
            if len(declared) == 1 and declared[0] is not None and initial is not None:
                declaration = declared[0]
                name = declaration.get("name")
                if (name and (declaration.get("typeName") or {}).get("name") == "address"
                        and caller(initial) == "msg.sender"):
                    candidates[node["id"]] = {"name": name, "declaration": declaration["id"],
                                              "initializer": initial["id"]}
        elif kind == "Assignment":
            writes.update(written_locals(node["leftHandSide"]))
        elif kind == "UnaryOperation" and node.get("operator") in {"++", "--", "delete"}:
            writes.update(written_locals(node["subExpression"]))
    candidates = {uid: binding for uid, binding in candidates.items()
                  if declarations[binding["name"]] == 1 and binding["name"] not in writes}
    if not candidates or declarations["msg"]:
        return {}

    uses = {}

    def visit(node, bindings):
        kind = node["nodeType"]
        if kind == "Identifier" and node.get("name") in bindings:
            uses[node["id"]] = bindings[node["name"]]
        if kind in {"Block", "UncheckedBlock"}:
            bindings = bindings.copy()
            for statement in node.get("statements", []):
                visit(statement, bindings)
                if binding := candidates.get(statement["id"]):
                    bindings[binding["name"]] = binding
            return
        for _, _, child in children(node):
            visit(child, bindings)

    visit(body, {})
    return uses


def normalize(node, sender_aliases=()):
    if node["id"] in sender_aliases:
        return ["msg.sender"]
    kind = node["nodeType"]
    identity = caller(node)
    if identity in {"msg.sender", "tx.origin", "msg.sig"}:
        return [identity]
    if kind == "Identifier":
        name = node.get("name")
        return [kind, name if name in OZ_NAMES or name in {"_msgSender", "owner", "hasRole",
                                                          "_checkRole", "_checkOwner"} else "_"]
    payload = [kind]
    for key in ("operator", "kind", "memberName", "typeName"):
        if isinstance(node.get(key), str):
            payload.append(node[key])
    if identity:
        payload.append(identity)
    payload.extend([field, index, normalize(child, sender_aliases)] for field, index, child in children(node))
    return payload


def written_state_targets(target):
    """Identifiers at the base of a syntactic write target."""
    kind = target["nodeType"]
    if kind == "Identifier":
        yield target
    elif kind in {"IndexAccess", "MemberAccess"}:
        key = "baseExpression" if kind == "IndexAccess" else "expression"
        yield from written_state_targets(target[key])
    elif kind == "TupleExpression":
        for _, _, item in children(target):
            yield from written_state_targets(item)


def written_state_names(target):
    yield from (node["name"] for node in written_state_targets(target))


def operation_kind(node, state_names):
    kind = node["nodeType"]
    if kind == "Assignment":
        if state_names.intersection(written_state_names(node["leftHandSide"])):
            return "state_write"
    if kind == "UnaryOperation" and node.get("operator") in {"++", "--", "delete"}:
        if state_names.intersection(written_state_names(node["subExpression"])):
            return "state_write"
    if kind != "FunctionCall":
        return None
    expression = node["expression"]
    name = callee(expression)
    if expression["nodeType"] == "Identifier" and name == "selfdestruct":
        return "selfdestruct_name_only"
    if name in {"grantRole", "_grantRole", "revokeRole", "_revokeRole", "_setRoleAdmin"}:
        return "role_management_name_only"
    if expression["nodeType"] == "FunctionCallOptions" and "value" in expression.get("names", []):
        return "call_with_value_option"
    if expression["nodeType"] == "MemberAccess" and name in {"transfer", "send"}:
        return "transfer_or_send_name_only"
    return None


def inheritance_order(contracts):
    """C3 order within the available source unit. Unknown bases leave the order unresolved."""
    names = {}
    for cid, node in contracts.items():
        names.setdefault(node.get("name"), []).append(cid)

    @lru_cache(maxsize=None)
    def linearize(cid, active=()):
        if cid in active:
            return None
        node = contracts[cid]
        resolved = node.get("linearizedBaseContracts")
        if resolved and all(base in contracts for base in resolved):
            return tuple(resolved)
        bases = []
        for specifier in reversed(node.get("baseContracts", [])):
            name = specifier["baseName"]
            ref = name.get("referencedDeclaration")
            if ref is None or ref < 0:
                matches = names.get(callee(name), [])
                ref = matches[0] if len(matches) == 1 else None
            if ref not in contracts:
                return None
            bases.append(ref)
        ancestor_orders = [linearize(base, (*active, cid)) for base in bases]
        if any(order is None for order in ancestor_orders):
            return None
        sequences = [list(order) for order in ancestor_orders] + [bases.copy()]
        result = [cid]
        while sequences := [sequence for sequence in sequences if sequence]:
            head = next((sequence[0] for sequence in sequences
                         if all(sequence[0] not in other[1:] for other in sequences)), None)
            if head is None:
                return None
            result.append(head)
            for sequence in sequences:
                if sequence[0] == head:
                    sequence.pop(0)
        return tuple(result)

    return {cid: linearize(cid) for cid in contracts}


def parameter_signature(function):
    def type_key(node):
        kind = node.get("nodeType")
        if kind == "ElementaryTypeName":
            name = node.get("name")
            return {"uint": "uint256", "int": "int256", "byte": "bytes1"}.get(name, name)
        if kind == "UserDefinedTypeName":
            path = node.get("pathNode") or node
            ref = path.get("referencedDeclaration", node.get("referencedDeclaration"))
            return ("declaration", ref) if ref is not None and ref >= 0 else callee(path)
        if kind == "ArrayTypeName":
            element = type_key(node.get("baseType") or {})
            length = node.get("length")
            if element and (length is None or length.get("value") is not None):
                return ("array", element, length.get("value") if length else None)
        return None

    signature = tuple(type_key(p.get("typeName") or {})
                      for p in function.get("parameters", {}).get("parameters", []))
    return signature if None not in signature else None


def select_declaration(order, declarations, name, arity, owner, reference=None, require_body=True):
    """Select the first visible implementation when one signature is established."""
    matches = [
        item for base in order for item in declarations[base]
        if item.get("name") == name
        and len(item.get("parameters", {}).get("parameters", [])) == arity
        and (item.get("visibility") != "private" or base == owner)
        and item.get("visibility") != "external"
    ]
    if reference is not None:
        signature = parameter_signature(reference)
        if signature is None:
            matches = [item for item in matches if item["id"] == reference["id"]
                       or reference["id"] in item.get("baseFunctions", ())]
        else:
            matches = [item for item in matches if parameter_signature(item) == signature]
    elif len(matches) > 1:
        signatures = {parameter_signature(item) for item in matches}
        if len(signatures) != 1 or None in signatures:
            return None
    return next((item for item in matches if not require_body or item.get("body")), None)


def resolve_internal_call(call, owner, runtime_order, orders, declarations, functions, contracts,
                          locals_in_scope, non_function_names):
    if call.get("kind") in {"structConstructorCall", "typeConversion"}:
        return None
    expression = call["expression"]
    if expression["nodeType"] == "FunctionCallOptions":
        expression = expression["expression"]
    kind = expression["nodeType"]
    name = callee(expression)
    reference = functions.get(expression.get("referencedDeclaration"))
    if reference and reference.get("body") and contracts.get(reference.get("scope"), {}).get("contractKind") == "library":
        return {"target": reference["id"], "resolution": "declaration_id", "name": name,
                "dispatch": "library"}
    if kind == "Identifier":
        dispatch = "internal"
        builtins = {"require", "assert", "revert", "selfdestruct", "keccak256", "sha256",
                    "ripemd160", "ecrecover", "addmod", "mulmod", "blockhash", "gasleft", "type"}
        if name in locals_in_scope or name in non_function_names or (name in builtins and all(
            item.get("name") != name for base in (orders[owner] or (owner,)) for item in declarations[base]
        )):
            return None
    elif kind == "MemberAccess":
        receiver = expression["expression"]
        if receiver["nodeType"] != "Identifier":
            return None
        qualifier = receiver.get("name")
        if qualifier == "super":
            dispatch = "super"
        elif qualifier != "this" and qualifier not in locals_in_scope:
            dispatch = "explicit_base"
        else:
            return None
    else:
        return None

    lexical = orders[owner]
    ref_id = expression.get("referencedDeclaration")
    reference = functions.get(ref_id)
    arity = len(call.get("arguments", []))
    if reference is not None:
        target_contract = contracts.get(reference.get("scope"), {})
        static_target = (target_contract.get("contractKind") == "library"
                         or reference.get("visibility") == "private"
                         or (kind == "MemberAccess" and dispatch == "explicit_base"
                             and reference.get("scope") in (lexical or ())[1:]))
        if static_target and reference.get("body"):
            return {"target": ref_id, "resolution": "declaration_id", "name": name, "dispatch": dispatch}
    if lexical is None or runtime_order is None:
        if dispatch == "explicit_base":
            return None
        return {"resolution": "unresolved", "name": name, "dispatch": dispatch,
                "reason": "incomplete_inheritance"}
    reason = "ambiguous_or_missing_target"
    if dispatch == "explicit_base":
        qualified = [cid for cid in lexical[1:] if contracts[cid].get("name") == qualifier]
        if len(qualified) != 1:
            return None
        target = select_declaration(orders[qualified[0]], declarations, name, arity, owner, reference)
    elif dispatch == "super":
        target = select_declaration(runtime_order[runtime_order.index(owner) + 1:],
                                    declarations, name, arity, owner, reference)
    else:
        if reference is None and not any(
            item.get("name") == name for cid in lexical for item in declarations[cid]
        ):
            return None
        initial = select_declaration(lexical, declarations, name, arity, owner, reference,
                                     require_body=False)
        if initial and initial.get("visibility") == "private":
            target = initial
        elif initial:
            target = select_declaration(runtime_order, declarations, name, arity, owner, initial)
            if target is None and not initial.get("body"):
                reason = "abstract_target"
        else:
            target = None
    if not target:
        return {"resolution": "unresolved", "name": name, "dispatch": dispatch,
                "reason": reason}
    return {"target": target["id"], "resolution": "hierarchy" if len(lexical) > 1 else "local",
            "name": name, "dispatch": dispatch}


def direct_guard_condition(statement, guards):
    """Match a bare require or a one-sided if/revert in statement order."""
    kind = statement["nodeType"]
    if kind == "ExpressionStatement":
        expression = statement["expression"]
        record = guards.get(expression["id"])
        if record and record["kind"] == "require":
            return {"guard": record["node"], "passing_condition": True,
                    **({"predicate_call_chain": record["predicate_call_chain"]}
                       if "predicate_call_chain" in record else {})}
    if kind == "IfStatement":
        record = guards.get(statement["id"])
        if not record:
            return None
        def reverts(branch):
            if not branch:
                return False
            if branch["nodeType"] == "Block":
                statements = branch.get("statements", [])
                return len(statements) == 1 and reverts(statements[0])
            return (branch["nodeType"] == "RevertStatement"
                    or branch["nodeType"] == "ExpressionStatement"
                    and branch["expression"]["nodeType"] == "FunctionCall"
                    and branch["expression"]["expression"]["nodeType"] == "Identifier"
                    and callee(branch["expression"]["expression"]) == "revert")

        true_reverts = reverts(statement.get("trueBody"))
        false_reverts = reverts(statement.get("falseBody"))
        if true_reverts != false_reverts:
            return {"guard": record["node"], "passing_condition": false_reverts,
                    **({"predicate_call_chain": record["predicate_call_chain"]}
                       if "predicate_call_chain" in record else {})}
    return None


def contract_call_evidence(contract, guards, candidates, by_id, contracts, orders, type_names,
                           observation=None, libraries=()):
    """Collect syntactic evidence in the context of one most-derived declaration."""
    cid = contract["id"]
    runtime_order = orders[cid]
    lineage = runtime_order or (cid,)
    declarations = {
        base: [node for node in contracts[base].get("nodes", [])
               if node["nodeType"] == "FunctionDefinition"]
        for base in dict.fromkeys((*lineage, *libraries))
    }
    functions = {fn["id"]: fn for functions_in_base in declarations.values()
                 for fn in functions_in_base}
    owners = {fn["id"]: base for base, members in declarations.items() for fn in members}
    modifiers = {
        base: [node for node in contracts[base].get("nodes", [])
               if node["nodeType"] == "ModifierDefinition"]
        for base in lineage
    }

    non_function_names = {
        node.get("name") for base in lineage for node in contracts[base].get("nodes", [])
        if node["nodeType"] in {"StructDefinition", "ErrorDefinition", "EventDefinition",
                                "EnumDefinition", "UserDefinedValueTypeDefinition"}
    } | type_names
    scoped_names = {
        declaration["id"]: {node.get("name") for node in walk(declaration)
                            if node["nodeType"] == "VariableDeclaration"}
        for declaration in [*functions.values(), *(node for base in lineage for node in modifiers[base])]
    }

    def resolve(call, owner, scope):
        dispatch_order = (owner,) if owner in libraries else runtime_order
        return resolve_internal_call(call, owner, dispatch_order, orders, declarations, functions,
                                     contracts, scoped_names[scope], non_function_names)

    def simple_helper(call, owner, scope, active):
        link = resolve(call, owner, scope)
        uid = link.get("target") if link else None
        if (uid is None or uid in active or functions[uid].get("modifiers")
                or not functions[uid].get("body")):
            return None
        statements = functions[uid]["body"].get("statements", [])
        return (uid, statements[0]) if len(statements) == 1 else None

    def predicate_origin(node, owner, scope, active=()):
        for sub in walk(node):
            if caller(sub) in {"msg.sender", "tx.origin", "_msgSender_name_only"}:
                return []
            if sub["nodeType"] != "FunctionCall":
                continue
            if callee(sub["expression"]) == "hasRole":
                return []
            target = simple_helper(sub, owner, scope, active)
            if target:
                uid, statement = target
                if statement["nodeType"] == "Return" and statement.get("expression"):
                    trail = predicate_origin(statement["expression"], owners[uid], uid, (*active, uid))
                    if trail is not None:
                        return [sub["id"], *trail]
        return None

    guards = guards.copy()
    for record in candidates:
        owner = record["scope"].get("ContractDefinition")
        scope = record["scope"].get("FunctionDefinition") or record["scope"].get("ModifierDefinition")
        if owner not in lineage or scope not in scoped_names or record["node"] in guards:
            continue
        trail = predicate_origin(by_id[record["condition"]], owner, scope)
        if trail:
            guards[record["node"]] = {**record, "predicate_call_chain": trail}

    def guard_statement(statement, owner, scope, active=()):
        guard = direct_guard_condition(statement, guards)
        if guard or statement["nodeType"] != "ExpressionStatement":
            return guard
        expression = statement["expression"]
        if expression["nodeType"] != "FunctionCall":
            return None
        target = simple_helper(expression, owner, scope, active)
        if target:
            uid, nested = target
            guard = guard_statement(nested, owners[uid], uid, (*active, uid))
            if guard:
                return {**guard, "guard_call_chain": [expression["id"], *guard.get("guard_call_chain", [])]}
        return None

    def modifier_definition(invocation, owner):
        name_node = invocation["modifierName"]
        name = callee(name_node)
        ref = name_node.get("referencedDeclaration")
        if "." in (name or ""):
            qualifier, name = name.rsplit(".", 1)
            search = [base for base in (orders[owner] or (owner,))
                      if contracts[base].get("name") == qualifier and base in modifiers]
        else:
            lexical = orders[owner] or (owner,)
            search = runtime_order or (owner,)
            if not any(m.get("name") == name for base in lexical for m in modifiers.get(base, ())):
                return None
        reference = next((m for base in search for m in modifiers[base] if m["id"] == ref), None)
        return select_declaration(search, modifiers, name, len(invocation.get("arguments") or []),
                                  owner, reference)

    if observation is not None:
        return observation(functions, owners, declarations, scoped_names, non_function_names, guards,
                           guard_statement, modifier_definition, runtime_order)

    def modifier_guards(invocation, owner):
        modifier = modifier_definition(invocation, owner)
        if not modifier:
            return []
        body = modifier["body"]
        if sum(n["nodeType"] == "PlaceholderStatement" for n in walk(body)) != 1:
            return []
        preceding = []
        for statement in body.get("statements", []):
            if statement["nodeType"] == "PlaceholderStatement":
                return preceding
            if guard := guard_statement(statement, owner, modifier["id"]):
                preceding.append({**guard, "modifier_invocation": invocation["id"]})
        return []

    calls, operations, entries, direct_sites, unlinked_modifiers = {}, {}, [], [], []
    outgoing, sites = {}, {}
    for uid, fn in functions.items():
        body = fn.get("body")
        if not body:
            continue
        locals_in_scope = scoped_names[uid]
        owner = owners[uid]
        state_names = {node["name"] for base in (orders[owner] or (owner,))
                       for node in contracts[base].get("nodes", [])
                       if node["nodeType"] == "VariableDeclaration"
                       and (base == owner or node.get("visibility") != "private")}
        base_state = state_names - locals_in_scope
        outgoing[uid], sites[uid] = [], []
        preceding = []
        for invocation in fn.get("modifiers", []):
            matched = modifier_guards(invocation, owner)
            preceding.extend(matched)
            name = callee(invocation["modifierName"])
            if owner == cid and not matched and name in {"onlyOwner", "onlyRole", "restricted"}:
                unlinked_modifiers.append({"function": uid, "invocation": invocation["id"], "name": name})
        for statement in body.get("statements", []):
            payload_ids = {node[key]["id"] for node in walk(statement)
                           for key in ("errorCall", "eventCall") if node.get(key)}
            for node in walk(statement):
                nid = node["id"]
                if op := operation_kind(node, base_state):
                    operations[nid] = {"node": nid, "function": uid, "kind": op}
                    sites[uid].append(nid)
                    if preceding and owner == cid:
                        direct_sites.append({"site": nid, "preceding_guards": list(preceding)})
                if node["nodeType"] != "FunctionCall" or nid in payload_ids:
                    continue
                target = resolve_internal_call(node, owner, runtime_order, orders, declarations,
                                               functions, contracts, locals_in_scope | state_names,
                                               non_function_names)
                if not target:
                    continue
                calls[nid] = {"call": nid, "function": uid, **target}
                outgoing[uid].append(nid)
                if preceding and owner == cid:
                    entries.append({"call": nid, "preceding_guards": list(preceding)})
            if guard := guard_statement(statement, owner, uid):
                preceding.append(guard)
            if statement["nodeType"] in {"Return", "RevertStatement", "Throw"}:
                break

    def downstream(start):
        target = calls[start].get("target")
        if target is None:
            return [], [start]
        pending = [(target, [start])]
        seen = {target}
        result, unresolved = [], set()
        for uid, path in pending:
            result.extend({"site": nid, "call_chain": path} for nid in sites.get(uid, []))
            for call in outgoing.get(uid, []):
                destination = calls[call].get("target")
                if destination is None:
                    unresolved.add(call)
                elif destination not in seen:
                    seen.add(destination)
                    pending.append((destination, [*path, call]))
        return result, sorted(unresolved)

    for entry in entries:
        entry["operation_paths"], entry["unresolved_calls"] = downstream(entry["call"])
    return {"calls": list(calls.values()), "operations": list(operations.values()),
            "entries_after_candidate_guard": entries,
            "direct_sites_after_candidate_guard": direct_sites,
            "named_modifiers_without_linked_guard": unlinked_modifiers}


def interprocedural_evidence(tree, conditions, imported_types=()):
    by_id = {node["id"]: node for node in walk(tree)}
    guards = {}
    for record in conditions:
        if record["kind"] not in {"require", "IfStatement"}:
            continue
        if (set(record["caller_forms"]) & {"msg.sender", "tx.origin", "_msgSender_name_only"}
                or record.get("local_sender_aliases")
                or any(sub["nodeType"] == "FunctionCall" and callee(sub["expression"]) == "hasRole"
                       for sub in walk(by_id[record["condition"]]))):
            guards[record["node"]] = record
    candidates = [record for record in conditions if record["kind"] in {"require", "IfStatement"}]
    contracts = {node["id"]: node for _, _, node in children(tree)
                 if node["nodeType"] == "ContractDefinition"}
    orders = inheritance_order(contracts)
    # Parse-only ASTs may omit FunctionCall.kind. A bare name used explicitly
    # as a user-defined type or as type(T) is evidence of a conversion.
    type_names = set(imported_types)
    for node in by_id.values():
        kind = node["nodeType"]
        if kind == "UserDefinedTypeName":
            name = callee(node.get("pathNode") or node)
            if name:
                type_names.add(name.split(".", 1)[0])
        if kind == "ContractDefinition":
            type_names.add(node["name"])
        if (kind == "FunctionCall" and callee(node["expression"]) == "type"
                and node["expression"]["nodeType"] == "Identifier"):
            for argument in node.get("arguments", []):
                if argument["nodeType"] == "Identifier":
                    type_names.add(argument["name"])
    result = []
    guarded_contracts = {record["scope"].get("ContractDefinition") for record in candidates}
    for cid, node in contracts.items():
        named_invocation = any(
            callee(invocation["modifierName"]) in {"onlyOwner", "onlyRole", "restricted"}
            for declaration in node.get("nodes", []) for invocation in declaration.get("modifiers", [])
        )
        if not named_invocation and guarded_contracts.isdisjoint(orders[cid] or (cid,)):
            continue
        evidence = contract_call_evidence(node, guards, candidates, by_id, contracts, orders, type_names)
        if any(evidence[key] for key in ("entries_after_candidate_guard", "direct_sites_after_candidate_guard",
                                        "named_modifiers_without_linked_guard")):
            result.append({"contract": cid, "linearized_bases": orders[cid], **evidence})
    return result


def analyze(tree, source, tokenize, imported_types=(), include_legacy_graph=True):
    nodes, conditions = [], []
    keep = set()
    for ordinal, node in enumerate(walk(tree), 1):
        node.setdefault("id", -ordinal)
    line_ends = [match.start() for match in re.finditer(b"\n", source)]
    counts = Counter()

    def visit(node, parent=None, edge=None, scope=None, retain_subtree=False, sender_uses=None):
        kind = node["nodeType"]
        uid = node.get("id")
        scope = dict(scope or {})
        if kind in CONTEXT:
            scope[kind] = uid
        if kind in {"FunctionDefinition", "ModifierDefinition"}:
            sender_uses = local_sender_uses(node)
        identity = caller(node)
        if kind in ORGANIZATION or identity:
            counts[kind] += 1
        if identity:
            counts[identity] += 1
        name = callee(node.get("expression")) if kind == "FunctionCall" else None
        if name in {"require", "assert", "revert"} and node["expression"]["nodeType"] == "Identifier":
            counts[name] += 1
        else:
            name = None
        condition = None
        if kind in {"IfStatement", "Conditional"}:
            condition = node.get("condition")
            name = kind
        elif name in {"require", "assert"} and node.get("arguments"):
            condition = node["arguments"][0]
        if condition:
            nested = list(walk(condition))
            identities = sorted({v for sub in nested if (v := caller(sub))})
            aliases = {sub["id"]: sender_uses[sub["id"]]
                       for sub in nested if sender_uses and sub["id"] in sender_uses}
            equality_operands = [operand for sub in nested if sub.get("operator") == "=="
                                 for field in ("leftExpression", "rightExpression")
                                 if (operand := sub.get(field))]
            record = {"node": uid, "condition": condition.get("id"), "kind": name,
                      "scope": scope, "caller_forms": identities,
                      "sender_equality": any(caller(op) == "msg.sender" for op in equality_operands),
                      "pattern": normalize(condition)}
            if aliases:
                record.update(
                    local_sender_aliases=[{"use": uid, **binding} for uid, binding in aliases.items()],
                    sender_equality_via_local_alias=any(op["id"] in aliases for op in equality_operands),
                    alias_normalized_pattern=normalize(condition, aliases),
                )
            conditions.append(record)
        if kind == "ContractDefinition":
            counts["contract_kind:" + node.get("contractKind", "unknown")] += 1
        if kind == "ImportDirective":
            path = node.get("file", "")
            if re.search(r"(?:^|/)@?openzeppelin/contracts(?:-upgradeable)?/access/", path, re.I):
                counts["oz_access_import"] += 1
        if kind == "InheritanceSpecifier":
            base = callee(node.get("baseName")) or ""
            if base.rsplit(".", 1)[-1] in OZ_NAMES:
                counts["oz_base_name_only"] += 1
        if kind == "ModifierInvocation":
            modifier = callee(node.get("modifierName"))
            if modifier in {"onlyOwner", "onlyRole", "restricted"}:
                counts["oz_modifier_name_only"] += 1
        if kind == "FunctionCall" and callee(node.get("expression")) in {
            "hasRole", "grantRole", "revokeRole", "renounceRole", "owner", "_checkRole", "_checkOwner"
        }:
            counts["ac_call_name_only"] += 1
        span = node.get("src")
        start = int(span.split(":")[0]) if span else -1
        child_fields = {field for field, _, _ in children(node)}
        attrs = {key: value for key, value in node.items()
                 if key not in child_fields and key not in {"id", "src", "nodeType"}}
        if kind in {"Literal", "YulLiteral"} and start >= 0:
            length = int(span.split(":")[1])
            attrs["source_spelling"] = source[start:start + length].decode("utf-8")
        if kind == "ModifierInvocation":
            attrs["modifier_name"] = callee(node.get("modifierName"))
        nodes.append([uid, parent, edge, kind, span,
                      bisect_right(line_ends, start - 1) + 1 if start >= 0 else None, attrs, scope])
        retain_subtree = retain_subtree or kind in STRUCTURAL_SUBTREES or bool(node.get("stateVariable"))
        if retain_subtree or kind in ORGANIZATION or kind in ADDITIONAL_CONSTRUCTS:
            keep.add(uid)
        for field, index, child in children(node):
            initializer = ((kind, field) in {("VariableDeclaration", "value"),
                                              ("VariableDeclarationStatement", "initialValue")})
            visit(child, uid, [field, index], scope, retain_subtree or child is condition or initializer,
                  sender_uses)

    visit(tree)
    # Retain relevant nodes, guard expressions and their ancestry. Each retained
    # edge refers to the original parent rather than a flattened substitute.
    for node in reversed(nodes):
        if node[0] in keep and node[1] is not None:
            keep.add(node[1])
    return {"node_fields": ["id", "parent", "edge", "type", "src", "line", "attributes", "scope"],
            "nodes": [n for n in nodes if n[0] in keep], "conditions": conditions,
            "counts": dict(counts), "construct_tokens": construct_tokens(tree, source, tokenize),
            "interprocedural": interprocedural_evidence(tree, conditions, imported_types)
            if include_legacy_graph else []}


def operation_statistics(evidence):
    """Count unique guard applications paired with an operation site in one source file."""
    counts = Counter()
    direct, indirect = set(), set()
    for contract in evidence:
        cid = contract["contract"]
        operations = {op["node"]: op for op in contract["operations"]}
        calls = {call["call"]: call for call in contract["calls"]}
        for record in contract.get("direct_sites_after_candidate_guard", []):
            site = record["site"]
            for guard in record["preceding_guards"]:
                direct.add((cid, operations[site]["function"], guard["guard"],
                            guard.get("modifier_invocation"), site, operations[site]["kind"]))
        for entry in contract["entries_after_candidate_guard"]:
            counts["entries_after_candidate_guard", "all"] += 1
            if entry["unresolved_calls"]:
                label = "with_operation" if entry["operation_paths"] else "without_operation"
                counts["entries_with_unresolved_calls", label] += 1
                for reason in {calls[uid]["reason"] for uid in entry["unresolved_calls"]}:
                    counts["unresolved_entry_reason", reason] += 1
            if not entry["unresolved_calls"] and not entry["operation_paths"]:
                counts["resolved_entries_without_operation", "all"] += 1
            for witness in entry["operation_paths"]:
                site = witness["site"]
                for guard in entry["preceding_guards"]:
                    indirect.add((cid, calls[entry["call"]]["function"], guard["guard"],
                                  guard.get("modifier_invocation"), site, operations[site]["kind"]))
        for record in contract.get("named_modifiers_without_linked_guard", []):
            counts["modifier_invocations_without_linked_guard", record["name"]] += 1
    for relation, pairs in (("direct_only", direct - indirect), ("internal_only", indirect - direct),
                            ("both", direct & indirect)):
        counts.update((relation, pair[-1]) for pair in pairs)
    return counts


OTHER, ZERO, ORIGIN = 1, 2, 4
MODES = {"all": OTHER | ZERO | ORIGIN, "other": OTHER,
         "without_zero": OTHER | ORIGIN, "without_origin": OTHER | ZERO}
EXTRA = {
    "ownership": {"transferOwnership", "_transferOwnership", "renounceOwnership",
                  "acceptOwnership"},
    "mint": {"mint", "_mint"},
    "burn": {"burn", "_burn", "burnFrom"},
    "upgrade": {"upgradeTo", "upgradeToAndCall", "_upgradeTo", "_upgradeToAndCall",
                "_setImplementation", "upgradeBeaconToAndCall", "_upgradeBeaconToAndCall",
                "_setBeacon"},
    "pause": {"pause", "_pause"},
    "unpause": {"unpause", "_unpause"},
}
NOMINAL = {"role_management_name_only", "selfdestruct_name_only",
           "transfer_or_send_name_only"}
def call_expression(node):
    expr = node["expression"]
    if expr["nodeType"] == "FunctionCallOptions":
        return expr["expression"]
    return expr


def recognize(node, state_names, declarations=()):
    base = operation_kind(node, state_names)
    target = (node.get("leftHandSide") if node["nodeType"] == "Assignment" else
              node.get("subExpression") if node.get("operator") in {"++", "--", "delete"} else None)
    if target and declarations:
        writes = list(written_state_targets(target))
        if any(isinstance(n.get("referencedDeclaration"), int) for n in writes):
            base = "state_write" if any(
                n["referencedDeclaration"] in declarations if isinstance(n.get("referencedDeclaration"), int)
                else n["name"] in state_names for n in writes
            ) else None
    found = {base: "name" if base in NOMINAL else "structural"} if base else {}
    if node["nodeType"] == "YulFunctionCall" and callee(node.get("functionName")) == "delegatecall":
        return {"delegatecall": "yul_structural"}
    if node["nodeType"] != "FunctionCall" or node.get("kind") in {"typeConversion", "structConstructorCall"}:
        return found
    expr = call_expression(node)
    name = callee(expr)
    for category, names in EXTRA.items():
        if name in names:
            found[category] = "name"
    if expr["nodeType"] == "MemberAccess" and name == "delegatecall":
        type_info = expr.get("typeDescriptions", {}).get("typeIdentifier", "")
        found["delegatecall"] = "solidity_typed" if "baredelegatecall" in type_info else "solidity_member"
    return found


def zero_address(node):
    if node["nodeType"] == "Literal":
        value = node.get("source_spelling", "").lower().replace("_", "")
        return value.startswith("0x") and len(value) == 42 and set(value[2:]) == {"0"}
    if node["nodeType"] != "FunctionCall":
        return False
    expr = node["expression"]
    arg = node.get("arguments", [])
    if utype(expr) != "address" or len(arg) != 1 or arg[0]["nodeType"] != "Literal":
        return False
    value = arg[0].get("source_spelling", arg[0].get("value", "")).lower().replace("_", "")
    return bool(value) and set(value.removeprefix("0x")) == {"0"}


def utype(node):
    if node["nodeType"] == "ElementaryTypeNameExpression":
        t = node.get("typeName")
        return t.get("name") if isinstance(t, dict) else t
    return callee(node)


def guard_bits(node, aliases):
    if node["id"] in aliases or caller(node) in {"msg.sender", "_msgSender_name_only", "tx.origin"}:
        return OTHER
    if node["nodeType"] == "FunctionCall" and callee(call_expression(node)) == "hasRole":
        return OTHER
    if node.get("operator") in {"==", "!="}:
        a, b = node["leftExpression"], node["rightExpression"]
        receivers = [caller(x) or ("msg.sender" if x["id"] in aliases else None) for x in (a, b)]
        if "tx.origin" in receivers and any(r in {"msg.sender", "_msgSender_name_only"} for r in receivers):
            return ORIGIN
        if any(receivers) and (zero_address(a) or zero_address(b)):
            return ZERO
    found = 0
    for _, _, child in children(node):
        found |= guard_bits(child, aliases)
    return found


def mask_set(mask):
    return 1 << mask


def label(observed, criterion):
    if not observed:
        return "no_entry"
    without = any(observed & mask_set(m) and not m & criterion for m in range(8))
    with_guard = any(observed & mask_set(m) and m & criterion for m in range(8))
    return "mixed" if without and with_guard else "guarded_only" if with_guard else "without_only"



def constructor(node):
    return node.get("kind") == "constructor" or bool(node.get("isConstructor"))


def runtime_entries(lineage, contracts):
    seen = set()
    for base in lineage:
        for node in contracts[base].get("nodes", ()):
            if (node["nodeType"] != "FunctionDefinition" or constructor(node)
                    or node.get("visibility") not in {"public", "external"}):
                continue
            kind, name = node.get("kind"), node.get("name")
            if not name or kind in {"fallback", "receive"}:
                key = (kind or "fallback",)
            elif node.get("functionSelector"):
                key = ("selector", node["functionSelector"])
            else:
                signature = parameter_signature(node)
                key = (name, signature) if signature is not None else (name, node["id"])
            if key not in seen:
                seen.add(key)
                if node.get("body"):
                    yield node["id"]


def compile_archived_unit(unit, installed, original):
    """Compile the archived settings and embedded sources, requesting only ASTs."""
    version = VERSION.search(original or "")
    binary = installed.get(tuple(map(int, version.groups()))) if version else None
    if not binary:
        return {}, {}, {"status": "original_compiler_unavailable"}
    archive = local_compilation_input(unit / "contract.json")
    sources = archive.get("sources", {})
    if not sources or any(not isinstance(value.get("content"), str) for value in sources.values()):
        return {}, {}, {"status": "incomplete_archived_sources"}
    settings = dict(archive.get("settings", {}), outputSelection={"*": {"": ["ast"]}})
    payload = json.dumps({"language": "Solidity", "sources": sources, "settings": settings})
    try:
        # Embedded sources satisfy imports without searching the checkout.
        proc = subprocess.run([binary, "--standard-json"], input=payload, text=True,
                              capture_output=True, timeout=30, cwd=Path(__file__).parent)
        start = proc.stdout.find("{")
        if start < 0:
            return {}, {}, {"status": "unit_compiler_error", "exit": proc.returncode}
        output = json.loads(proc.stdout[start:])
    except subprocess.TimeoutExpired:
        return {}, {}, {"status": "unit_timeout"}
    except (OSError, ValueError):
        return {}, {}, {"status": "unit_output_error"}
    errors = [item.get("message", "")[:350] for item in output.get("errors", ())
              if item.get("severity") == "error"]
    if errors:
        return {}, {}, {"status": "unit_diagnostic", "diagnostics": errors[:3]}
    asts = {key: value["ast"] for key, value in output.get("sources", {}).items() if "ast" in value}
    return asts, {key: sources[key]["content"].encode() for key in asts}, {
        "status": "ok" if asts else "unit_no_ast", "original_version": original,
        "build": compiler_info(binary)[0].splitlines()[-1],
        "input_sha256": hashlib.sha256(payload.encode()).hexdigest(),
    }


def unit_observations(trees, sources, features, selected):
    """Measure guarded and unguarded syntactic chains on one unprojected AST unit."""
    by_id, location, parent_scope = {}, {}, {}
    contracts = {}
    conditions = {c["node"]: c for f in features.values() for c in f["conditions"]
                  if c["kind"] in {"require", "IfStatement"}}
    def index(node, key, contract_id=None):
        uid = node["id"]
        by_id[uid] = node
        location[uid] = key
        if node["nodeType"] == "ContractDefinition":
            contract_id = uid
            contracts[uid] = node
        parent_scope[uid] = contract_id
        for _, _, child in children(node):
            index(child, key, contract_id)
    for key, tree in trees.items():
        index(tree, key)
    # The compact AST used isConstructor before 0.5, when continue in a
    # do-while still jumped to the body instead of testing the condition.
    legacy_do_continue = any(n["nodeType"] == "FunctionDefinition" and "isConstructor" in n
                             for n in by_id.values())
    orders = inheritance_order(contracts)
    state_declarations = {n["id"] for contract in contracts.values()
                          for n in contract.get("nodes", ()) if n["nodeType"] == "VariableDeclaration"}
    guards = {uid: record for uid, record in conditions.items()
              if set(record["caller_forms"]) & {"msg.sender", "tx.origin", "_msgSender_name_only"}
              or record.get("local_sender_aliases")
              or any(n["nodeType"] == "FunctionCall" and callee(n.get("expression")) == "hasRole"
                     for n in walk(by_id[record["condition"]]))}
    type_names = {c["name"] for c in contracts.values()}
    for n in by_id.values():
        if n["nodeType"] == "UserDefinedTypeName":
            name = callee(n.get("pathNode") or n)
            if name:
                type_names.add(name.split(".", 1)[0])
    library_links = defaultdict(set)
    for node in by_id.values():
        if node["nodeType"] != "FunctionCall":
            continue
        target = call_expression(node).get("referencedDeclaration")
        owner = parent_scope.get(target)
        if owner in contracts and contracts[owner].get("contractKind") == "library":
            library_links[parent_scope[node["id"]]].add(owner)

    def dependencies(lineage):
        seen = set(lineage)
        queue = list(lineage)
        for contract in queue:
            for library in sorted(library_links[contract] - seen):
                seen.add(library)
                queue.append(library)
        return tuple(queue[len(lineage):])

    inventory, pairs = {}, {}
    origin_flags = defaultdict(set)
    for cid, contract in contracts.items():
        lineage = orders[cid] or (cid,)
        libraries = dependencies(lineage)

        def observe(functions, owners, declarations, locals_by_scope, non_function_names, scoped_guards,
                    guard_statement, modifier_definition, runtime_order):
            outgoing, sites, gaps = defaultdict(set), defaultdict(set), defaultdict(set)
            per_context = {}
            bodies = {uid: fn for uid, fn in functions.items() if fn.get("body")}
            normal_exits = {uid: set() for uid in bodies}
            return_dependents = defaultdict(set)
            collecting = False

            def bits(guard):
                record = conditions[guard["guard"]]
                origin = by_id[record["condition"]]
                trail = guard.get("predicate_call_chain")
                if trail:
                    # Prefer the predicate body when its compiler target is known.
                    ref = call_expression(by_id[trail[-1]]).get("referencedDeclaration")
                    candidate = by_id.get(ref, {}).get("body") or {}
                    stmts = candidate.get("statements", ())
                    if len(stmts) == 1 and stmts[0].get("expression"):
                        origin = stmts[0]["expression"]
                aliases = {a["use"] for a in record.get("local_sender_aliases", ())}
                return guard_bits(origin, aliases) or OTHER

            @lru_cache(maxsize=None)
            def state_candidates(owner, scope):
                return {n["name"] for base in (orders[owner] or (owner,))
                        for n in contracts[base].get("nodes", ())
                        if n["nodeType"] == "VariableDeclaration"
                        and (base == owner or n.get("visibility") != "private")} - locals_by_scope[scope]

            @lru_cache(maxsize=None)
            def call_link(uid, scope, owner):
                order = (owner,) if owner in libraries else runtime_order
                return resolve_internal_call(
                    by_id[uid], owner, order, orders, declarations, functions, contracts,
                    locals_by_scope[scope] | state_candidates(owner, scope), non_function_names)

            def add_operation(uid, fn_id, categories, states, position):
                if location[uid] not in selected:
                    return
                context_categories = per_context.setdefault(uid, ({}, position))[0]
                context_categories.update(
                    (category, level) for category, level in categories.items()
                    if level != "name" or category not in context_categories)
                inventory.setdefault(uid, (position, {}))[1].update(
                    (category, level) for category, level in categories.items()
                    if level != "name" or category not in inventory[uid][1])
                for mask in states:
                    sites[fn_id].add((uid, mask))

            def inspect(node, states, fn_id, scope, owner, state_names):
                if not collecting or not node:
                    return
                for item in walk(node):
                    uid, kind = item["id"], item["nodeType"]
                    link = None
                    if states and kind == "FunctionCall":
                        link = call_link(uid, scope, owner)
                        if link:
                            if link.get("target") is None:
                                gaps[fn_id].add((uid, link["reason"]))
                            else:
                                for mask in states:
                                    outgoing[fn_id].add((link["target"], mask))
                        expr = call_expression(item)
                        if expr["nodeType"] == "MemberAccess" and expr["expression"].get("name") == "this":
                            gaps[fn_id].add((uid, "self_external_dispatch"))
                    categories = recognize(item, state_names, state_declarations)
                    if categories:
                        ref = (link or {}).get("target")
                        if ref is None and kind == "FunctionCall":
                            ref = call_expression(item).get("referencedDeclaration")
                        target = by_id.get(ref, {})
                        if target.get("nodeType") == "FunctionDefinition" and target.get("body"):
                            for category in categories.keys() & EXTRA.keys():
                                categories[category] = "resolved"
                        add_operation(uid, fn_id, categories, states, item["src"])
                    if kind == "InlineAssembly" and isinstance(item.get("operations"), str):
                        assembly = COMMENTS.sub(" ", item["operations"])
                        for match in re.finditer(r"\bdelegatecall\s*\(", assembly):
                            virtual = f"{uid}:{match.start()}"
                            location[virtual] = location[uid]
                            add_operation(virtual, fn_id, {"delegatecall": "legacy_assembly_token"},
                                          states, item["src"])

            def contains_placeholder(node):
                return node is not None and any(n["nodeType"] == "PlaceholderStatement" for n in walk(node))

            def visit(statement, states, fn_id, scope, owner, state_names, returned,
                      resume_body=None, loop=None):
                if not statement or (not collecting and not states):
                    return states
                kind = statement["nodeType"]
                if kind in {"Block", "UncheckedBlock"}:
                    for nested in statement.get("statements", ()):
                        states = visit(nested, states, fn_id, scope, owner, state_names,
                                       returned, resume_body, loop)
                    return states
                if kind == "PlaceholderStatement" and resume_body is not None:
                    return resume_body(states)
                if kind == "IfStatement":
                    inspect(statement["condition"], states, fn_id, scope, owner, state_names)
                    branches = (statement.get("trueBody"), statement.get("falseBody"))
                    branch_guard = guard_statement(statement, owner, scope)
                    passing = None
                    if branch_guard:
                        passing = 0 if branch_guard["passing_condition"] else 1
                    elif resume_body is not None and statement["id"] in scoped_guards:
                        candidates = [i for i, body in enumerate(branches) if contains_placeholder(body)]
                        if len(candidates) == 1:
                            passing = candidates[0]
                            branch_guard = {"guard": statement["id"], **scoped_guards[statement["id"]]}
                    returns = set()
                    for i, branch in enumerate(branches):
                        incoming = ({x | bits(branch_guard) for x in states}
                                    if i == passing else states)
                        returns.update(visit(branch, incoming, fn_id, scope, owner,
                                             state_names, returned, resume_body, loop))
                    return returns
                if kind in {"ForStatement", "WhileStatement", "DoWhileStatement"}:
                    states = visit(statement.get("initializationExpression"), states, fn_id, scope,
                                   owner, state_names, returned, resume_body, loop)
                    condition = statement.get("condition")
                    literal = None
                    if condition is None:
                        literal = "true"
                    elif condition["nodeType"] == "Literal" and condition.get("kind") == "bool":
                        literal = condition.get("value")
                    do_while = kind == "DoWhileStatement"
                    if not do_while:
                        inspect(condition, states, fn_id, scope, owner, state_names)
                    breaks, continues = set(), set()
                    body_states = states if do_while or literal != "false" else set()
                    following = visit(statement["body"], body_states, fn_id, scope, owner,
                                      state_names, returned, resume_body, (breaks, continues))
                    if do_while and legacy_do_continue:
                        if collecting and continues:
                            gaps[fn_id].add((statement["id"], "legacy_do_while_continue_beyond_bound"))
                        # The next body visit lies outside the one-iteration bound.
                        continues.clear()
                    following = visit(statement.get("loopExpression"), following | continues,
                                      fn_id, scope, owner, state_names, returned, resume_body, loop)
                    inspect(condition, following, fn_id, scope, owner, state_names)
                    # Preserve the zero/one-iteration bound and only join actual exit kinds.
                    exits = breaks
                    if literal != "true":
                        exits.update(following)
                        if not do_while:
                            exits.update(states)
                    return exits
                if kind == "TryStatement":
                    inspect(statement["externalCall"], states, fn_id, scope, owner, state_names)
                    return set().union(*(visit(clause["block"], states, fn_id, scope, owner,
                                               state_names, returned, resume_body, loop)
                                         for clause in statement.get("clauses", ())))
                inspect(statement, states, fn_id, scope, owner, state_names)
                if kind == "Return":
                    returned.update(states)
                    return set()
                if kind in {"Break", "Continue"}:
                    if loop is not None:
                        loop[kind == "Continue"].update(states)
                    return set()
                if kind in {"RevertStatement", "Throw"}:
                    return set()
                if kind == "ExpressionStatement":
                    expression = statement["expression"]
                    if expression["nodeType"] == "FunctionCall":
                        target = (call_link(expression["id"], scope, owner) or {}).get("target")
                        if (expression["expression"]["nodeType"] == "Identifier"
                                and callee(expression["expression"]) == "revert"):
                            return set()
                        if target in normal_exits:
                            if not collecting:
                                return_dependents[target].add(fn_id)
                            return {incoming | tail for incoming in states
                                    for tail in normal_exits[target]}
                guard = guard_statement(statement, owner, scope)
                if guard:
                    return {x | bits(guard) for x in states}
                return states

            modifier_layers = {}
            for uid, fn in bodies.items():
                owner = owners[uid]
                layers = []
                for invocation in fn.get("modifiers", ()):
                    if invocation.get("kind") == "baseConstructorSpecifier":
                        gaps[uid].add((invocation["id"], "base_constructor_edge"))
                        continue
                    modifier = modifier_definition(invocation, owner)
                    if modifier is None:
                        gaps[uid].add((invocation["id"], "unresolved_modifier"))
                    elif sum(n["nodeType"] == "PlaceholderStatement"
                             for n in walk(modifier["body"])) > 1:
                        gaps[uid].add((invocation["id"], "multiple_modifier_placeholders"))
                    layers.append((invocation, modifier))
                modifier_layers[uid] = layers

            def visit_callable(uid):
                fn = bodies[uid]
                layers = modifier_layers[uid]
                owner = owners[uid]
                fn_state = state_candidates(owner, uid)
                seen_layers = set()

                @lru_cache(maxsize=None)
                def wrapped(index, states):
                    seen_layers.add(index)
                    returned = set()
                    if index == len(layers):
                        following = visit(fn["body"], states, uid, uid, owner, fn_state, returned)
                    else:
                        invocation, modifier = layers[index]
                        for argument in invocation.get("arguments") or ():
                            inspect(argument, states, uid, uid, owner, fn_state)
                        if modifier is None:
                            return wrapped(index + 1, states)
                        scope = modifier["id"]
                        modifier_owner = parent_scope[scope]
                        following = visit(
                            modifier["body"], states, uid, scope, modifier_owner,
                            state_candidates(modifier_owner, scope), returned,
                            resume_body=lambda incoming: wrapped(index + 1, frozenset(incoming)))
                    # A Solidity return leaves this body and resumes the enclosing modifier.
                    return following | returned

                exits = wrapped(0, frozenset({0}))
                if collecting:
                    # Preserve the inventory even for layers suppressed by a modifier.
                    for index in range(len(layers) + 1):
                        if index not in seen_layers:
                            wrapped(index, frozenset())
                wrapped.cache_clear()
                return exits

            # Compute the least fixed point of normal-return guard masks first.
            # An empty set means this approximation has found no normal return,
            # while {0} is a normal return with no identified evidence.
            pending = deque(bodies)
            queued = set(bodies)
            while pending:
                uid = pending.popleft()
                queued.remove(uid)
                added = visit_callable(uid) - normal_exits[uid]
                if added:
                    normal_exits[uid].update(added)
                    for caller_id in sorted(return_dependents[uid] - queued):
                        pending.append(caller_id)
                        queued.add(caller_id)

            collecting = True
            for uid in bodies:
                visit_callable(uid)
            call_link.cache_clear()
            state_candidates.cache_clear()
            return outgoing, sites, gaps, per_context

        graph, sites, gaps, per_context = contract_call_evidence(
            contract, guards, conditions.values(), by_id, contracts, orders, type_names,
            observation=observe, libraries=libraries)
        if contract.get("contractKind") != "contract":
            continue
        abstract = contract.get("abstract") or contract.get("fullyImplemented") is False
        roots = {
            "runtime": () if abstract else runtime_entries(lineage, contracts),
            "constructor": (n["id"] for n in contract.get("nodes", ())
                            if n["nodeType"] == "FunctionDefinition" and constructor(n) and n.get("body")),
        }
        for phase, entries in roots.items():
            for entry in entries:
                pending = [(entry, 0)]
                visited = set(pending)
                seen_sites = defaultdict(int)
                frontier = set()
                if phase == "constructor" and (orders[cid] is None or any(
                    constructor(n) for base in lineage[1:] for n in contracts[base].get("nodes", ())
                    if n["nodeType"] == "FunctionDefinition"
                )):
                    frontier.add((entry, "base_constructor_chain"))
                for fn, prior in pending:
                    frontier.update(gaps[fn])
                    for operation, mask in sites[fn]:
                        seen_sites[operation] |= mask_set(prior | mask)
                    for callee_id, mask in graph[fn]:
                        edge = (callee_id, prior | mask)
                        if edge not in visited:
                            visited.add(edge)
                            pending.append(edge)
                if frontier:
                    origin_flags[location[entry]].add((phase, cid, entry, tuple(sorted(frontier))))
                for operation, masks in seen_sites.items():
                    categories, _ = per_context[operation]
                    pairs[phase, cid, entry, operation] = masks, sorted(frontier), categories
    evidence = {key: {"sites": [], "pairs": [], "frontiers": [], "unresolved_hierarchies": []}
                for key in selected}
    for cid, order in orders.items():
        key = location[cid]
        if order is None and key in evidence:
            evidence[key]["unresolved_hierarchies"].append(cid)
    for uid, (position, categories) in inventory.items():
        evidence[location[uid]]["sites"].append((uid, position, categories))
    for (phase, cid, entry, uid), (masks, frontier, categories) in pairs.items():
        evidence[location[uid]]["pairs"].append(
            (phase, cid, entry, uid, masks, frontier, categories, location[entry]))
    for key, flags in origin_flags.items():
        if key in evidence:
            evidence[key]["frontiers"] = sorted(flags)
    return evidence


def sample(paths, size):
    groups = {False: [], True: []}
    for path in paths:
        groups["/extracted_contracts/" in path].append(path)
    selected = []
    for index, group in enumerate(groups.values()):
        count = min(len(group), size // 2 + size % 2 * index)
        selected.extend(sorted(group, key=lambda p: hashlib.sha256(p.encode()).digest())[:count])
    return selected


def direct_features(trees, sources, selected, tokenize):
    # Compiler node IDs are unit-wide. Yul nodes without IDs get unit-wide
    # synthetic IDs before any constituent AST is visited.
    synthetic = -1
    for tree in trees.values():
        for node in walk(tree):
            if "id" not in node:
                node["id"] = synthetic
                synthetic -= 1
    for key, tree in trees.items():
        for node in walk(tree):
            if node["nodeType"] in {"Literal", "YulLiteral"} and node.get("src"):
                start, size, *_ = map(int, node["src"].split(":"))
                if start >= 0:
                    node["source_spelling"] = sources[key][start:start+size].decode("utf-8")
    features = {key: analyze(tree, sources[key], tokenize, include_legacy_graph=False)
                for key, tree in trees.items()}
    for value in features.values():
        for key in ("nodes", "node_fields", "interprocedural", "construct_tokens"):
            value.pop(key, None)
    evidence = unit_observations(trees, sources, features, selected)
    return {key: {"features": features[key], **evidence[key]} for key in selected}


def direct_job(paths, local, installed, tokenize):
    """Treat the archived unit as a context and emit only manifest files."""
    source_inputs = {}
    versions = {}
    for path in paths:
        try:
            source_inputs[path] = (local / path).read_bytes()
        except OSError:
            continue
        versions[path] = original_compiler(path, local)
    typed_rows = {}
    archived_paths = [path for path in source_inputs if "/extracted_contracts/" in path]
    unit_result = {"status": "no_archived_unit"}
    if archived_paths:
        parent = archived_paths[0].partition("/extracted_contracts/")[0]
        version = versions[archived_paths[0]].get("original_version")
        trees, archive_sources, unit_result = compile_archived_unit(local / parent, installed, version)
        if trees:
            source_keys = defaultdict(list)
            for key in trees:
                source_keys[key.replace("\n", "")].append(key)
            matched = {}
            for path in archived_paths:
                keys = source_keys[path.partition("/extracted_contracts/")[2]]
                if len(keys) == 1 and source_inputs[path] == archive_sources[keys[0]]:
                    matched[path] = keys[0]
            if matched:
                try:
                    results = direct_features(trees, archive_sources, set(matched.values()), tokenize)
                    typed_rows = {path: results[key] for path, key in matched.items()}
                except (KeyError, ValueError, TypeError, RecursionError, IndexError, AttributeError) as error:
                    unit_result = {**unit_result, "status": "unit_analysis_error",
                                   "detail": f"{type(error).__name__}: {error}"}
    for path in paths:
        source = source_inputs.get(path)
        compiler = dict(versions.get(path, {}))
        evidence = None
        mode = "file_fallback"
        if source is None:
            status = "source_unavailable"
        elif path in typed_rows:
            mode = "typed_unit"
            status = "ok"
            evidence = typed_rows[path]
        else:
            tree, provenance = parse(source, installed, compiler.get("original_version"))
            compiler.update(provenance)
            status = provenance.get("status", "ok")
            if tree:
                try:
                    evidence = direct_features({path: tree}, {path: source}, {path}, tokenize)[path]
                except (KeyError, ValueError, TypeError, RecursionError, IndexError, AttributeError) as error:
                    status = "processing_error"
                    compiler["detail"] = f"{type(error).__name__}: {error}"
        if "/extracted_contracts/" in path:
            compiler["unit_attempt"] = unit_result
            if unit_result["status"] == "ok" and mode != "typed_unit":
                compiler["fallback_reason"] = "source_key_or_content_mismatch"
        digest = hashlib.sha256(source).hexdigest() if source is not None else None
        saved = (zlib.compress(json.dumps(evidence, separators=(",", ":")).encode(), 3)
                 if evidence is not None else None)
        yield path, mode, status, digest, json.dumps(compiler), saved


def summarize_direct(db, study):
    totals, results = Counter(), Counter()
    storage_bytes = 0

    def tally(mode, phase, unit, category, level, mask, incomplete):
        for lane in (mode, "combined"):
            for evidence in (level, "all_evidence"):
                key = lane, phase, unit, category, evidence
                results[key, mask, incomplete] += 1

    for mode, status, evidence in db.execute(
        "select mode,status,evidence from ast_direct_files where study=?", (study,)
    ):
        totals[mode, status] += 1
        if evidence is None:
            continue
        storage_bytes += len(evidence)
        record = json.loads(zlib.decompress(evidence))
        observations = defaultdict(int)
        flags = set()
        for phase, contract, fn, uid, masks, reasons, categories, entry_source in record["pairs"]:
            observations[phase, uid] |= masks
            if reasons:
                flags.add((phase, uid))
            for category, level in categories.items():
                tally(mode, phase, "pair", category, level, masks, bool(reasons))
        for uid, _, categories in record["sites"]:
            runtime = observations["runtime", uid]
            constructors = observations["constructor", uid]
            phases = [p for p, states in (("runtime", runtime), ("constructor", constructors)) if states]
            for category, level in categories.items():
                tally(mode, "inventory", "site", category, level, runtime | constructors,
                      any((phase, uid) in flags for phase in phases))
                for phase in phases:
                    tally(mode, phase, "site", category, level, observations[phase, uid],
                          (phase, uid) in flags)
                if runtime and constructors:
                    tally(mode, "both_phases", "site", category, level, runtime | constructors,
                          ("runtime", uid) in flags or ("constructor", uid) in flags)

    grouped = defaultdict(Counter)
    for (key, masks, incomplete), n in results.items():
        for policy, criterion in MODES.items():
            output = grouped[(*key, policy)]
            output["total"] += n
            output[label(masks, criterion)] += n
            output["incomplete"] += incomplete * n
            output["zero_observed"] += n * any(masks & mask_set(m) and m & ZERO for m in range(8))
            output["origin_observed"] += n * any(masks & mask_set(m) and m & ORIGIN for m in range(8))
    return {
        "status": [[*key, n] for key, n in sorted(totals.items())],
        "evidence_bytes": storage_bytes,
        "aggregates": [[*key, dict(counter)] for key, counter in sorted(grouped.items())],
        "observed_masks": [[*key, mask, inc, n] for (key, mask, inc), n in sorted(results.items())],
    }


def run_direct(args, paths, manifest, installed, tokenize):
    if not args.local_corpus:
        raise SystemExit("--direct-operations requires --local-corpus")
    local = args.local_corpus.resolve()
    target_files = paths if args.full else sample(paths, args.pilot_size)
    identity = {
        "script": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "reference": hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
        "manifest": hashlib.sha256(manifest).hexdigest(),
        "source": str(local), "revision": REVISION, "full": args.full,
        "sample_size": None if args.full else args.pilot_size,
        "compilers": {str(v): [name, Path(name).stat().st_size, Path(name).stat().st_mtime_ns]
                      for v, name in sorted(installed.items())},
    }
    study = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    db = sqlite3.connect(Path(__file__).with_name("ac_ast_results.sqlite"), timeout=120)
    db.execute("""create table if not exists ast_direct_files (
        study text, path text, mode text, status text, sha256 text, compiler text, evidence blob,
        primary key (study,path))""")
    db.execute("""create table if not exists ast_direct_runs (
        study text primary key, configuration text, status text, summary text)""")
    db.execute("insert or ignore into ast_direct_runs values (?,?,?,null)",
               (study, json.dumps(identity), "running"))
    db.commit()
    completed = set(db.execute("select path,status from ast_direct_files where study=?", (study,)))
    by_unit = defaultdict(list)
    for path in target_files:
        unit, sep, _ = path.partition("/extracted_contracts/")
        by_unit[(unit if sep else path, bool(sep))].append(path)
    # Retry a whole unit when necessary so a resumed context never depends on which
    # of its selected files were completed first.
    done = {path for path, status in completed if not args.retry_failures or status == "ok"}
    pending = [group for group in by_unit.values() if not all(path in done for path in group)]
    print(f"Direct study {study} ({len(target_files)} files, {len(pending)} pending groups)", flush=True)
    started = time.monotonic()
    newly_processed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i in range(0, len(pending), 48):
            batch = pending[i:i+48]
            for rows in pool.map(lambda group: list(direct_job(group, local, installed, tokenize)), batch):
                db.executemany("insert or replace into ast_direct_files values (?,?,?,?,?,?,?)",
                               ((study, *row) for row in rows))
                db.commit()
                newly_processed += len(rows)
            print(f"{i+len(batch)}/{len(pending)} groups, {newly_processed} files, "
                  f"{time.monotonic()-started:.1f} s", flush=True)
    outcome = summarize_direct(db, study)
    stored_paths = {path for path, in db.execute("select path from ast_direct_files where study=?", (study,))}
    if set(target_files) != stored_paths:
        raise RuntimeError("Manifest coverage mismatch")
    outcome.update(study=study, files=len(stored_paths), groups=len(by_unit),
                   seconds=time.monotonic()-started)
    db.execute("update ast_direct_runs set status='complete', summary=? where study=?",
               (json.dumps(outcome), study))
    db.commit()
    print(json.dumps({k: v for k, v in outcome.items() if k not in {"aggregates", "observed_masks"}}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="process the whole original file list")
    parser.add_argument("--direct-operations", action="store_true", help="analyze original AST units before projection")
    parser.add_argument("--local-corpus", type=Path, help="directory containing organized_contracts")
    parser.add_argument("--pilot-size", type=int, default=24)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--retry-failures", action="store_true")
    parser.add_argument("--limit-new", type=int, help="cap work in this invocation and resume later")
    args = parser.parse_args()
    if args.workers < 1 or args.pilot_size < 0:
        parser.error("workers must be positive and pilot size nonnegative")
    installed = compilers()
    if not installed:
        parser.error("no Solidity compiler found")
    methods = legacy_regex()
    tokenize = reference_constructs()
    manifest = LIST.read_bytes()
    paths = list(dict.fromkeys(line.removeprefix("./smart-contract-fiesta/")
                               for line in manifest.decode().splitlines() if line.strip()))
    if args.direct_operations:
        if args.limit_new is not None:
            parser.error("--limit-new is incompatible with --direct-operations")
        return run_direct(args, paths, manifest, installed, tokenize)
    dlt = [("DLT", str(path.relative_to(ARTIFACT))) for path in
           sorted((ARTIFACT / "dataset/handcrafted/src").rglob("*.sol"))]
    jobs = dlt + [("Zellic", path) for path in (paths if args.full else sample(paths, args.pilot_size))]
    source_id = str(args.local_corpus.resolve()) if args.local_corpus else REVISION
    pilot_paths = set(sample(paths, args.pilot_size))
    script_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    setup = json.dumps({"extractor_sha256": script_hash,
                        "reference_sha256": hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
                        "compiler_installations": {
                            ".".join(map(str, version)): [binary, Path(binary).stat().st_size,
                                                           Path(binary).stat().st_mtime_ns]
                            for version, binary in sorted(installed.items())},
                        "file_list_sha256": hashlib.sha256(manifest).hexdigest(),
                        "regex_sha256": hashlib.sha256((ARTIFACT / "data-finder.py").read_bytes()).hexdigest()})
    db = sqlite3.connect(Path(__file__).with_name("ac_ast_results.sqlite"))
    db.execute("""CREATE TABLE IF NOT EXISTS ast_files_v2 (
        cohort TEXT, path TEXT, source_id TEXT, setup TEXT, status TEXT, sha256 TEXT,
        origin TEXT, compiler TEXT, regex TEXT, features TEXT, structure_zlib BLOB, pilot_source_zlib BLOB,
        PRIMARY KEY (cohort,path,source_id,setup))""")
    db.commit()

    def run(job):
        cohort, path = job
        payload = None
        compiler, baseline, features = {}, {}, {}
        structure = None
        origin = None
        status = "ok"
        try:
            payload, origin = get_source(cohort, path, args.local_corpus)
        except (OSError, ValueError, KeyError) as error:
            status = "source_unavailable"
            compiler["detail"] = str(error)
        if payload is not None:
            try:
                # The workshop read_file() uses text mode with universal newlines.
                # Keep the original bytes for source matching and AST offsets.
                code = payload.decode().replace("\r\n", "\n").replace("\r", "\n")
                baseline = {"sender": methods["count_checks"](methods["strip_comments_and_strings"](code)),
                            "opz_columns": methods["findACContractOPZ"](code)}
                metadata = (original_compiler(path, args.local_corpus)
                            if cohort == "Zellic" else {"metadata_status": "not_applicable"})
                tree, compiler = parse(payload, installed, metadata.get("original_version"))
                compiler.update(metadata)
                if tree is None:
                    status = compiler["status"]
                else:
                    imported_types = (imported_interface_names(tree, path, args.local_corpus)
                                      if cohort == "Zellic" else ())
                    features = analyze(tree, payload, tokenize, imported_types)
                    structural_fields = {key: features.pop(key) for key in ("node_fields", "nodes")}
                    structure = zlib.compress(json.dumps(structural_fields, separators=(",", ":")).encode())

            except (ValueError, KeyError, TypeError, RecursionError, OSError) as error:
                status = "processing_error"
                compiler["detail"] = str(error)
        digest = hashlib.sha256(payload).hexdigest() if payload is not None else None
        stored_source = (zlib.compress(payload) if payload is not None and
                         cohort == "Zellic" and path in pilot_paths else None)
        return (*job, source_id, setup, status, digest, origin, json.dumps(compiler),
                json.dumps(baseline), json.dumps(features), structure, stored_source)

    existing = {(a, b): state for a, b, state in db.execute(
        "SELECT cohort,path,status FROM ast_files_v2 WHERE source_id=? AND setup=?", (source_id, setup))}
    pending = [job for job in jobs if job not in existing or
               (args.retry_failures and existing[job] != "ok")]
    if args.limit_new is not None:
        if args.limit_new < 0:
            parser.error("--limit-new must be nonnegative")
        pending = pending[:args.limit_new]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for index in range(0, len(pending), 64):
            for row in pool.map(run, pending[index:index + 64]):
                db.execute("INSERT OR REPLACE INTO ast_files_v2 VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", row)
                db.commit()
            print(f"{min(index + 64, len(pending))}/{len(pending)} newly processed", flush=True)
    selected = set(jobs)
    totals, comparison, patterns = Counter(), Counter(), Counter()
    constructs, file_prevalence, scopes, compilers_used, caller_forms = (Counter() for _ in range(5))
    token_files, metadata_status, alias_patterns = Counter(), Counter(), Counter()
    operation_totals = Counter()
    for cohort, path, status, regex, features, compiler in db.execute(
        "SELECT cohort,path,status,regex,features,compiler FROM ast_files_v2 WHERE source_id=? AND setup=?",
        (source_id, setup)):
        if (cohort, path) not in selected:
            continue
        totals[(cohort, status)] += 1
        compiler_record = json.loads(compiler)
        metadata_status[(cohort, compiler_record.get("metadata_status", "not_checked"),
                         compiler_record.get("selection", "no_ast"))] += 1
        if status != "ok":
            continue
        baseline = json.loads(regex)
        result = json.loads(features)
        for key, n in operation_statistics(result.get("interprocedural", [])).items():
            operation_totals[(cohort, *key)] += n
        token_files.update((cohort, token) for token in result["construct_tokens"])
        build = compiler_record["build"].splitlines()[-1]
        compilers_used[(cohort, build, compiler_record["mode"])] += 1
        for kind, count in result["counts"].items():
            constructs[(cohort, kind)] += count
            file_prevalence[(cohort, kind)] += 1
        cond = result["conditions"]
        legacy = any(baseline["sender"].values())
        structural = any(c["sender_equality"] and c["kind"] != "Conditional" for c in cond)
        comparison[(cohort, legacy, structural)] += 1
        for c in cond:
            if "alias_normalized_pattern" in c:
                alias_patterns[(cohort, c["kind"], json.dumps(
                    c["alias_normalized_pattern"], separators=(",", ":")))] += 1
            for form in c["caller_forms"]:
                caller_forms[(cohort, c["kind"], form)] += 1
                scope = ("modifier" if "ModifierDefinition" in c["scope"] else
                         "function" if "FunctionDefinition" in c["scope"] else "other")
                scopes[(cohort, scope, form)] += 1
            if any(x != "msg.sig" for x in c["caller_forms"]):
                patterns[(cohort, c["kind"], json.dumps(c["pattern"], separators=(",", ":")))] += 1
    summary = {"target_count": len(jobs), "completed_records": sum(totals.values()),
               "general_construct_files": [[*k, v] for k, v in sorted(token_files.items())],
               "metadata_and_selection": [[*k, v] for k, v in sorted(metadata_status.items())],
               "construct_occurrences": [[*k, v] for k, v in sorted(constructs.items())],
               "construct_files": [[*k, v] for k, v in sorted(file_prevalence.items())],
               "caller_conditions": [[*k, v] for k, v in sorted(caller_forms.items())],
               "caller_scopes": [[*k, v] for k, v in sorted(scopes.items())],
               "compiler_builds": [[*k, v] for k, v in sorted(compilers_used.items())],
               "population": "source files", "file_list_size": len(paths), "run": vars(args),
               "status": [[*k, v] for k, v in sorted(totals.items())],
               "guard_operation_statistics": [[*k, v] for k, v in sorted(operation_totals.items())],
               "sender_regex_vs_ast": [[*k, v] for k, v in sorted(comparison.items())],
               "caller_patterns": [[*k, v] for k, v in patterns.most_common()],
               "local_sender_alias_patterns": [[*k, v] for k, v in alias_patterns.most_common()]}
    db.execute("CREATE TABLE IF NOT EXISTS ast_summaries_v2 (run TEXT PRIMARY KEY, summary TEXT)")
    db.execute("INSERT OR REPLACE INTO ast_summaries_v2 VALUES (?,?)",
               (json.dumps([source_id, setup, args.full, args.pilot_size]),
                json.dumps(summary, default=str)))
    db.commit()
    print(json.dumps({**summary, "caller_patterns": summary["caller_patterns"][:8]}, default=str))


if __name__ == "__main__":
    main()
