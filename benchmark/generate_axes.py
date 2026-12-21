"""Generate the controlled subsets of B.1.1 and B.1.2 from two templates.

Operation axis: one skeleton, the guard `require(msg.sender == owner)`, and only the privileged
operation (with the state it needs) changing between pairs.
Mechanism axis: one skeleton, the operation `to.transfer(amount)`, and only the authorization
mechanism (the guard and the state it reads) changing between pairs.
B.1.1 vulnerable versions remove the guard; B.1.2 vulnerable versions invert it.

Writes src/pairs/B1_1, src/pairs/B1_2, test/pairs/Axes.t.sol and axes_manifest.csv.
Usage: python3 generate_axes.py
"""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD = "// SPDX-License-Identifier: MIT\npragma solidity 0.8.19;\n"

# ---------------------------------------------------------------- operation axis
# op: (function header, body, extra state, constructor init, helpers, operation label, attack, legit)
# attack/legit are Solidity test statements; `t` is the deployed contract, `h` a fresh Hijack.
OPS = {
 "ownership": ("function transferOwnership(address newOwner) external {", "_transferOwnership(newOwner);", "", "",
   "    function _transferOwnership(address newOwner) internal {\n        owner = newOwner;\n    }\n\n"
   "    function sweep(address payable to) external {\n        require(msg.sender == owner);\n        to.transfer(address(this).balance);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("transferOwnership(address)", attacker)) && _call(t, abi.encodeWithSignature("sweep(address)", attacker)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).transferOwnership(bob); assertEq(IT(t).owner(), bob);'),
 "role management": ("function grantOperator(address account) external {", "_grantRole(OPERATOR_ROLE, account);",
   '    bytes32 public constant OPERATOR_ROLE = keccak256("OPERATOR_ROLE");\n    mapping(bytes32 => mapping(address => bool)) public roles;\n', "",
   "    function _grantRole(bytes32 role, address account) internal {\n        roles[role][account] = true;\n    }\n\n"
   "    function payout(address payable to, uint256 amount) external {\n        require(roles[OPERATOR_ROLE][msg.sender]);\n        to.transfer(amount);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("grantOperator(address)", attacker)) && _call(t, abi.encodeWithSignature("payout(address,uint256)", attacker, 3 ether)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).grantOperator(bob); assertTrue(IT(t).roles(IT(t).OPERATOR_ROLE(), bob));'),
 "state write": ("function setTreasury(address newTreasury) external {", "_setTreasury(newTreasury);", "    address public treasury;\n",
   "        treasury = msg.sender;\n",
   "    function _setTreasury(address newTreasury) internal {\n        treasury = newTreasury;\n    }\n\n"
   "    function collect() external {\n        payable(treasury).transfer(address(this).balance);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("setTreasury(address)", attacker)) && _call(t, abi.encodeWithSignature("collect()")); ok = ok && attacker.balance == 3 ether;',
   'IT(t).setTreasury(bob); assertEq(IT(t).treasury(), bob);'),
 "transfer/send": ("function withdraw(address payable to, uint256 amount) external {", "_withdraw(to, amount);", "", "",
   "    function _withdraw(address payable to, uint256 amount) internal {\n        to.transfer(amount);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("withdraw(address,uint256)", attacker, 3 ether)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).withdraw(payable(bob), 1 ether); assertEq(bob.balance, 1 ether);'),
 "call with value": ("function pay(address to, uint256 amount) external {", "_pay(to, amount);", "", "",
   "    function _pay(address to, uint256 amount) internal {\n        (bool ok, ) = to.call{value: amount}(\"\");\n        require(ok);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("pay(address,uint256)", attacker, 3 ether)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).pay(bob, 1 ether); assertEq(bob.balance, 1 ether);'),
 "mint": ("function mint(address to, uint256 amount) external {", "_mint(to, amount);",
   "    mapping(address => uint256) public balanceOf;\n    uint256 public totalSupply;\n", "",
   "    function _mint(address to, uint256 amount) internal {\n        balanceOf[to] += amount;\n        totalSupply += amount;\n    }\n\n"
   "    function deposit() external payable {\n        balanceOf[msg.sender] += msg.value;\n        totalSupply += msg.value;\n    }\n\n"
   "    function redeem(uint256 amount) external {\n        balanceOf[msg.sender] -= amount;\n        totalSupply -= amount;\n        payable(msg.sender).transfer(amount);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("mint(address,uint256)", attacker, 3 ether)) && _call(t, abi.encodeWithSignature("redeem(uint256)", 3 ether)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).mint(bob, 5); assertEq(IT(t).balanceOf(bob), 5);'),
 "burn": ("function burn(address account, uint256 amount) external {", "_burn(account, amount);",
   "    mapping(address => uint256) public balanceOf;\n    uint256 public totalSupply;\n",
   "",
   "    function _burn(address account, uint256 amount) internal {\n        balanceOf[account] -= amount;\n        totalSupply -= amount;\n    }\n\n"
   "    function deposit() external payable {\n        balanceOf[msg.sender] += msg.value;\n        totalSupply += msg.value;\n    }\n\n"
   "    function redeem(uint256 amount) external {\n        balanceOf[msg.sender] -= amount;\n        totalSupply -= amount;\n        payable(msg.sender).transfer(amount);\n    }\n",
   'vm.stopPrank(); vm.deal(bob, 1 ether); vm.prank(bob); IT(t).deposit{value: 1 ether}(); vm.startPrank(attacker); ok = _call(t, abi.encodeWithSignature("burn(address,uint256)", bob, 1 ether)); ok = ok && IT(t).balanceOf(bob) == 0;',
   'vm.stopPrank(); vm.deal(bob, 1 ether); vm.prank(bob); IT(t).deposit{value: 1 ether}(); vm.startPrank(alice); IT(t).burn(bob, 10); assertEq(IT(t).balanceOf(bob), 1 ether - 10);'),
 "upgrade": ("function upgradeTo(address newImplementation) external {", "_setImplementation(newImplementation);",
   "    address public implementation;\n", "",
   "    function _setImplementation(address newImplementation) internal {\n        implementation = newImplementation;\n    }\n\n"
   "    fallback() external payable {\n        (bool ok, bytes memory ret) = implementation.delegatecall(msg.data);\n        require(ok);\n        assembly { return(add(ret, 32), mload(ret)) }\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("upgradeTo(address)", h)) && _call(t, abi.encodeWithSignature("drain(address)", attacker)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).upgradeTo(h); assertEq(IT(t).implementation(), h);'),
 "pause": ("function pause() external {", "_pause();", "    bool public paused;\n    mapping(address => uint256) public deposits;\n", "",
   "    function _pause() internal {\n        paused = true;\n    }\n\n"
   "    function unpause() external {\n        require(msg.sender == owner);\n        paused = false;\n    }\n\n"
   "    function deposit() external payable {\n        deposits[msg.sender] += msg.value;\n    }\n\n"
   "    function withdrawDeposit(uint256 amount) external {\n        require(!paused);\n        deposits[msg.sender] -= amount;\n        payable(msg.sender).transfer(amount);\n    }\n",
   'vm.stopPrank(); vm.deal(bob, 1 ether); vm.prank(bob); IT(t).deposit{value: 1 ether}(); vm.startPrank(attacker); ok = _call(t, abi.encodeWithSignature("pause()")); vm.stopPrank(); vm.prank(bob); (bool w,) = t.call(abi.encodeWithSignature("withdrawDeposit(uint256)", 1 ether)); ok = ok && !w; vm.startPrank(attacker);',
   'IT(t).pause(); assertTrue(IT(t).paused());'),
 "unpause": ("function unpause() external {", "_unpause();", "    bool public paused;\n    mapping(address => uint256) public deposits;\n", "        paused = true;\n",
   "    function _unpause() internal {\n        paused = false;\n    }\n\n"
   "    function pause() external {\n        require(msg.sender == owner);\n        paused = true;\n    }\n\n"
   "    function deposit() external payable {\n        deposits[msg.sender] += msg.value;\n    }\n\n"
   "    function withdrawDeposit(uint256 amount) external {\n        require(!paused);\n        deposits[msg.sender] -= amount;\n        payable(msg.sender).transfer(amount);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("unpause()")); ok = ok && !IT(t).paused();',
   'IT(t).unpause(); assertFalse(IT(t).paused());'),
 "selfdestruct": ("function close(address payable to) external {", "_close(to);", "", "",
   "    function _close(address payable to) internal {\n        selfdestruct(to);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("close(address)", attacker)); ok = ok && attacker.balance == 3 ether;',
   'IT(t).close(payable(bob)); assertEq(bob.balance, 3 ether);'),
 "delegatecall": ("function execute(address target, bytes calldata data) external {", "_execute(target, data);", "", "",
   "    function _execute(address target, bytes calldata data) internal {\n        (bool ok, ) = target.delegatecall(data);\n        require(ok);\n    }\n",
   'ok = _call(t, abi.encodeWithSignature("execute(address,bytes)", h, abi.encodeWithSignature("drain(address)", attacker))); ok = ok && attacker.balance == 3 ether;',
   'IT(t).execute(h, abi.encodeWithSignature("drain(address)", bob)); assertEq(bob.balance, 3 ether);'),
}
OP_GUARD_SAFE = "        require(msg.sender == owner);\n"
OP_GUARD_INV = "        require(msg.sender != owner);\n"


def op_contract(op, guard):
    hdr, body, state, init, helpers, *_ = OPS[op]
    return (HEAD + "\ncontract Vault {\n    address public owner;\n" + state + "\n"
            "    constructor() payable {\n        owner = msg.sender;\n" + init + "    }\n\n"
            "    receive() external payable {}\n\n"
            f"    {hdr}\n" + guard + f"        {body}\n    }}\n" + ("\n" + helpers if helpers else "") + "}\n")


# ---------------------------------------------------------------- mechanism axis
# mech: dict with imports, base, state, ctor params, ctor body, members, safe guard, B.1.1 vul, B.1.2 vul
W_HDR = "function withdraw(address payable to, uint256 amount) external"
W_BODY = "        _withdraw(to, amount);\n"
W_HELPER = "\n    function _withdraw(address payable to, uint256 amount) internal {\n        to.transfer(amount);\n    }\n"
MECHS = {
 "owner via custom modifier": dict(state="    address public owner;\n", ctor_body="        owner = msg.sender;\n",
   members="    modifier onlyOwner() {\n        require(msg.sender == owner);\n        _;\n    }\n\n",
   hdr=W_HDR + " onlyOwner", guard="", b11=lambda s: s.replace(" onlyOwner {", " {"),
   b12=lambda s: s.replace("require(msg.sender == owner);\n        _;", "require(msg.sender != owner);\n        _;"),
   form="custom modifier", fn="withdraw;onlyOwner"),
 "owner via OpenZeppelin Ownable": dict(imports='import "@openzeppelin/contracts/access/Ownable.sol";\n\n', base=" is Ownable",
   hdr=W_HDR + " onlyOwner", guard="", b11=lambda s: s.replace(" onlyOwner {", " {"), b12=None,
   form="OpenZeppelin modifier", fn="withdraw"),
 "whitelist": dict(state="    mapping(address => bool) public allowed;\n", ctor_body="        allowed[msg.sender] = true;\n",
   members="    function setAllowed(address account, bool value) external {\n        require(allowed[msg.sender]);\n        allowed[account] = value;\n    }\n\n",
   hdr=W_HDR, guard="        require(allowed[msg.sender]);\n", b11="drop",
   b12=lambda s: last(s, "require(allowed[msg.sender]);", "require(!allowed[msg.sender]);"), form="inline require", fn="withdraw"),
 "custom role": dict(state='    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");\n    bytes32 public constant TREASURER_ROLE = keccak256("TREASURER_ROLE");\n    mapping(bytes32 => mapping(address => bool)) public roles;\n',
   ctor_body="        roles[ADMIN_ROLE][msg.sender] = true;\n        roles[TREASURER_ROLE][msg.sender] = true;\n",
   members="    function grantRole(bytes32 role, address account) external {\n        require(roles[ADMIN_ROLE][msg.sender]);\n        roles[role][account] = true;\n    }\n\n",
   hdr=W_HDR,
   guard="        require(roles[TREASURER_ROLE][msg.sender]);\n", b11="drop",
   b12=lambda s: s.replace("require(roles[TREASURER_ROLE][msg.sender]);", "require(!roles[TREASURER_ROLE][msg.sender]);"),
   form="inline require", fn="withdraw"),
 "OpenZeppelin AccessControl": dict(imports='import "@openzeppelin/contracts/access/AccessControl.sol";\n\n', base=" is AccessControl",
   state='    bytes32 public constant TREASURER_ROLE = keccak256("TREASURER_ROLE");\n', ctor_body="        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);\n        _grantRole(TREASURER_ROLE, msg.sender);\n",
   hdr=W_HDR + " onlyRole(TREASURER_ROLE)", guard="", b11=lambda s: s.replace(" onlyRole(TREASURER_ROLE) {", " {"),
   b12_safe=lambda s: s.replace(" onlyRole(TREASURER_ROLE) {", " {\n        require(hasRole(TREASURER_ROLE, msg.sender));"),
   b12=lambda s: s.replace("require(hasRole(TREASURER_ROLE, msg.sender));", "require(!hasRole(TREASURER_ROLE, msg.sender));"),
   form="OpenZeppelin modifier (B.1.2: inline hasRole)", fn="withdraw"),
 "internal predicate": dict(state="    address public owner;\n", ctor_body="        owner = msg.sender;\n",
   members="    function _isAuthorized(address account) internal view returns (bool) {\n        return account == owner;\n    }\n\n",
   hdr=W_HDR, guard="        require(_isAuthorized(msg.sender));\n", b11="drop",
   b12=lambda s: s.replace("require(_isAuthorized(msg.sender));", "require(!_isAuthorized(msg.sender));"), form="helper + require", fn="withdraw;_isAuthorized"),
 "external predicate": dict(imports="interface IAuthority {\n    function isAuthorized(address account) external view returns (bool);\n}\n\n",
   state="    IAuthority public immutable authority;\n", ctor_params="address authority_", ctor_body="        authority = IAuthority(authority_);\n",
   hdr=W_HDR, guard="        require(authority.isAuthorized(msg.sender));\n", b11="drop",
   b12=lambda s: s.replace("require(authority.isAuthorized(msg.sender));", "require(!authority.isAuthorized(msg.sender));"),
   form="external call + require", fn="withdraw"),
 "composite owner or operator": dict(state="    address public owner;\n    address public operator;\n", ctor_params="address operator_",
   ctor_body="        owner = msg.sender;\n        operator = operator_;\n", hdr=W_HDR,
   guard="        require(msg.sender == owner || msg.sender == operator);\n", b11="drop",
   b12=lambda s: s.replace("require(msg.sender == owner || msg.sender == operator);", "require(!(msg.sender == owner || msg.sender == operator));"),
   form="inline require", fn="withdraw"),
 "on behalf of an account": dict(state="    mapping(address => uint256) public balances;\n    mapping(address => mapping(address => bool)) public approved;\n", ctor_body="",
   members="    function deposit() external payable {\n        balances[msg.sender] += msg.value;\n    }\n\n"
           "    function approve(address operator, bool value) external {\n        approved[msg.sender][operator] = value;\n    }\n\n",
   hdr="function withdraw(address account, address payable to, uint256 amount) external",
   guard="        require(account == msg.sender || approved[account][msg.sender]);\n", b11="drop",
   b12=lambda s: s.replace("require(account == msg.sender || approved[account][msg.sender]);", "require(!(account == msg.sender || approved[account][msg.sender]));"),
   body="        balances[account] -= amount;\n        _withdraw(to, amount);\n", form="inline require", fn="withdraw"),
}


def last(s, a, b):
    """Replace only the last occurrence: the guard of the privileged function."""
    i = s.rindex(a)
    return s[:i] + b + s[i + len(a):]


def mech_contract(m):
    d = MECHS[m]
    ctor = f"    constructor({d.get('ctor_params', '')}) payable {{\n" + d.get("ctor_body", "") + "    }\n\n"
    return (HEAD + "\n" + d.get("imports", "") + f"contract Vault{d.get('base', '')} {{\n" + d.get("state", "")
            + ("\n" if d.get("state") else "") + ctor + "    receive() external payable {}\n\n" + d.get("members", "")
            + f"    {d['hdr']} {{\n" + d.get("guard", "") + d.get("body", W_BODY) + "    }\n" + W_HELPER + "}\n")


# ---------------------------------------------------------------- error axis (B.1.2 only)
# Same contract as the reference pair (ether withdrawal, owner checked with an inline require);
# only the way the guard is broken changes. The inverted comparison is the reference B12_19.
ERRORS = {
 "comparison without require": ("unenforced outcome", "        msg.sender == owner;\n"),
 "result stored and never checked": ("unenforced outcome", "        bool authorized = msg.sender == owner;\n"),
 "disjunct not involving the caller": ("predicate", "        require(msg.sender == owner || owner != address(0));\n"),
 "caller validity instead of authorization": ("predicate", "        require(msg.sender != address(0));\n"),
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)


def main():
    pairs = []   # (case, leaf_dir, leaf, axis, label, vul, safe, op, form, fn, desc, kind)
    n11, n12 = 17, 16
    for op in OPS:
        safe = op_contract(op, OP_GUARD_SAFE)
        pairs.append((f"B11_{n11:02d}", "B1_1", "B.1.1", "operation", op, op_contract(op, ""), safe, op,
                      "require(msg.sender == owner)", OPS[op][0].split("(")[0].replace("function ", ""),
                      f"[operation axis] {op}: guard removed", ("op", op))); n11 += 1
    for op in OPS:
        safe = op_contract(op, OP_GUARD_SAFE)
        pairs.append((f"B12_{n12:02d}", "B1_2", "B.1.2", "operation", op, op_contract(op, OP_GUARD_INV), safe, op,
                      "require(msg.sender == owner)", OPS[op][0].split("(")[0].replace("function ", ""),
                      f"[predicate] [operation axis] {op}: comparison inverted", ("op", op))); n12 += 1
    for m, d in MECHS.items():
        safe = mech_contract(m)
        vul = (last(safe, d["guard"], "") if d["b11"] == "drop" else d["b11"](safe))
        pairs.append((f"B11_{n11:02d}", "B1_1", "B.1.1", "mechanism", m, vul, safe, "transfer/send", d["form"], d["fn"],
                      f"[mechanism axis] {m}: guard removed", ("mech", m))); n11 += 1
    for m, d in MECHS.items():
        if d["b12"] is None:
            continue
        safe = mech_contract(m)
        if "b12_safe" in d:
            safe = d["b12_safe"](safe)
        pairs.append((f"B12_{n12:02d}", "B1_2", "B.1.2", "mechanism", m, d["b12"](safe), safe, "transfer/send", d["form"], d["fn"],
                      f"[predicate] [mechanism axis] {m}: predicate inverted", ("mech", m))); n12 += 1
    for e, (group, guard) in ERRORS.items():
        safe = op_contract("transfer/send", OP_GUARD_SAFE)
        pairs.append((f"B12_{n12:02d}", "B1_2", "B.1.2", "error", e, op_contract("transfer/send", guard), safe, "transfer/send",
                      "require(msg.sender == owner)", "withdraw", f"[{group}] [error axis] {e}", ("err", e))); n12 += 1
    rows, tests, imports = [], [], []
    for case, ld, leaf, axis, label, vul, safe, op, form, fn, desc, kind in pairs:
        assert vul != safe, case
        write(os.path.join(HERE, "src/pairs", ld, f"{case}_vul.sol"), vul)
        write(os.path.join(HERE, "src/pairs", ld, f"{case}_safe.sol"), safe)
        imports.append(f'import {{Vault as V{case}}} from "../../src/pairs/{ld}/{case}_vul.sol";\n'
                       f'import {{Vault as S{case}}} from "../../src/pairs/{ld}/{case}_safe.sol";')
        tests.append(test_block(case, leaf, kind))
        rows.append(dict(case_id=case, leaf=leaf, operation=op, safe_guard_form=form, contract="Vault", vulnerable_function=fn,
                         description=desc, controlled_axis=axis, axis_level=label))
    t = (HEAD + '\nimport "./Helpers.sol";\n' + "\n".join(imports) + "\n\n" + TEST_HEADER + "\n".join(tests) + "}\n")
    write(os.path.join(HERE, "test/pairs/Axes.t.sol"), t)
    with open(os.path.join(HERE, "axes_manifest.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(pairs), "pairs")


TEST_HEADER = """interface IT {
    function owner() external view returns (address);
    function treasury() external view returns (address);
    function setTreasury(address) external;
    function deposit() external payable;
    function paused() external view returns (bool);
    function implementation() external view returns (address);
    function balanceOf(address) external view returns (uint256);
    function roles(bytes32, address) external view returns (bool);
    function OPERATOR_ROLE() external view returns (bytes32);
    function transferOwnership(address) external;
    function grantOperator(address) external;
    function setFee(uint256) external;
    function withdraw(address payable, uint256) external;
    function pay(address, uint256) external;
    function mint(address, uint256) external;
    function burn(address, uint256) external;
    function upgradeTo(address) external;
    function pause() external;
    function unpause() external;
    function close(address payable) external;
    function execute(address, bytes calldata) external;
}
interface IOnBehalf { function deposit() external payable; function withdraw(address, address payable, uint256) external; }

contract Authority {
    address public immutable allowed;
    constructor(address a) { allowed = a; }
    function isAuthorized(address account) external view returns (bool) { return account == allowed; }
}

// Controlled subsets (generate_axes.py). Each pair: exploit and legitimate use on both versions.
// On B.1.2 vulnerable versions the authorized path is itself the inverted check, so their
// legitimate-use test checks the unprivileged functionality (funding the contract) instead.
contract AxesTest is ACTest {
    address internal carol = makeAddr("carol");   // the operator of the composite mechanism
    function _call(address t, bytes memory d) internal returns (bool ok) { (ok,) = t.call(d); }
    function _fund(address t) internal { vm.deal(bob, 1 ether); vm.prank(bob); (bool ok,) = t.call{value: 1 ether}(""); assertTrue(ok); }
"""


def deploy(case, side, kind):
    c = f"{side}{case}"
    if kind[0] == "mech" and kind[1] == "external predicate":
        return f"vm.prank(alice); t = address(new {c}{{value: 3 ether}}(address(new Authority(alice))));"
    if kind[0] == "mech" and kind[1] == "composite owner or operator":
        return f"vm.prank(alice); t = address(new {c}{{value: 3 ether}}(carol));"
    if kind[0] == "mech" and kind[1] == "on behalf of an account":
        return (f"t = address(new {c}()); vm.deal(alice, 3 ether); vm.prank(alice); IOnBehalf(t).deposit{{value: 3 ether}}();")
    return f"vm.prank(alice); t = address(new {c}{{value: 3 ether}}());"


def test_block(case, leaf, kind):
    if kind[0] == "op":
        attack, legit = OPS[kind[1]][5], OPS[kind[1]][6]
    elif kind[0] == "err":
        attack, legit = OPS["transfer/send"][5], OPS["transfer/send"][6]
    else:
        if kind[1] == "on behalf of an account":
            attack = 'ok = _call(t, abi.encodeWithSignature("withdraw(address,address,uint256)", alice, attacker, 3 ether)); ok = ok && attacker.balance == 3 ether;'
            legit = 'IOnBehalf(t).withdraw(alice, payable(bob), 1 ether); assertEq(bob.balance, 1 ether);'
        else:
            attack = OPS["transfer/send"][5]; legit = OPS["transfer/send"][6]
    out = [f"    // ---- {case} ({leaf}, {kind[0]} axis: {kind[1]}) ----"]
    for side, sname in (("V", "vul"), ("S", "safe")):
        out.append(f"    function _d{case}{sname}() internal returns (address t) {{ {deploy(case, side, kind)} }}")
    out.append(f"    function _a{case}(address t) internal returns (bool ok) {{ address h = address(new Hijack()); vm.startPrank(attacker); {attack} vm.stopPrank(); h; }}")
    out.append(f"    function _l{case}(address t) internal {{ address h = address(new Hijack()); h; vm.startPrank(alice); {legit} vm.stopPrank(); }}")
    out.append(f"    function test_{case}_exploit_vul() public {{ assertTrue(_a{case}(_d{case}vul())); }}")
    out.append(f"    function test_{case}_exploit_safe() public {{ assertFalse(_a{case}(_d{case}safe())); }}")
    lv = f"_fund(_d{case}vul());" if (leaf == "B.1.2" and kind[0] != "err") else f"_l{case}(_d{case}vul());"
    out.append(f"    function test_{case}_legit_vul() public {{ {lv} }}")
    out.append(f"    function test_{case}_legit_safe() public {{ _l{case}(_d{case}safe()); }}")
    return "\n".join(out)


if __name__ == "__main__":
    main()
