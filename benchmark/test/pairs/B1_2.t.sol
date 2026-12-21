// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "./Helpers.sol";
import {Registry as V01} from "../../src/pairs/B1_2/B12_01_vul.sol";
import {Registry as S01} from "../../src/pairs/B1_2/B12_01_safe.sol";
import {Points as V02} from "../../src/pairs/B1_2/B12_02_vul.sol";
import {Points as S02} from "../../src/pairs/B1_2/B12_02_safe.sol";
import {Oracle as V03} from "../../src/pairs/B1_2/B12_03_vul.sol";
import {Oracle as S03} from "../../src/pairs/B1_2/B12_03_safe.sol";
import {Ownable2 as V04} from "../../src/pairs/B1_2/B12_04_vul.sol";
import {Ownable2 as S04} from "../../src/pairs/B1_2/B12_04_safe.sol";
import {Payroll as V05} from "../../src/pairs/B1_2/B12_05_vul.sol";
import {Payroll as S05} from "../../src/pairs/B1_2/B12_05_safe.sol";
import {Custody as V06} from "../../src/pairs/B1_1/B11_38_vul.sol";
import {Custody as S06} from "../../src/pairs/B1_1/B11_38_safe.sol";
import {Marketplace as V07} from "../../src/pairs/B1_2/B12_07_vul.sol";
import {Marketplace as S07} from "../../src/pairs/B1_2/B12_07_safe.sol";

contract B1_2Test is ACTest {
    function _call(address t, bytes memory d) internal returns (bool ok) { (ok,) = t.call(d); }

    // 01 inverted equality
    function _a01(address t) internal returns (bool) { vm.prank(attacker); return _call(t, abi.encodeWithSignature("transferOwnership(address)", attacker)) && V01(t).owner() == attacker; }
    function _l01(address t) internal { vm.prank(alice); V01(t).transferOwnership(bob); assertEq(V01(t).owner(), bob); }
    function test_B12_01_exploit_vul() public { vm.prank(alice); assertTrue(_a01(address(new V01()))); }
    function test_B12_01_exploit_safe() public { vm.prank(alice); assertFalse(_a01(address(new S01()))); }
    // legit on the vulnerable version: the owner itself cannot transfer (the check is inverted),
    // so the legitimate path is shown on the safe version only, and on vul we check a guarded function still works.
    function test_B12_01_legit_vul() public { vm.prank(alice); V01 v = new V01(); vm.prank(alice); v.setRecord("a", bob); assertEq(v.records("a"), bob); }
    function test_B12_01_legit_safe() public { vm.prank(alice); _l01(address(new S01())); }

    // 02 missing revert
    function _a02(address t) internal returns (bool) { vm.prank(attacker); return _call(t, abi.encodeWithSignature("mint(address,uint256)", attacker, 1e24)) && V02(t).balanceOf(attacker) == 1e24; }
    function _l02(address t) internal { vm.prank(alice); V02(t).mint(bob, 3); assertEq(V02(t).balanceOf(bob), 3); }
    function test_B12_02_exploit_vul() public { vm.prank(alice); assertTrue(_a02(address(new V02()))); }
    function test_B12_02_exploit_safe() public { vm.prank(alice); assertFalse(_a02(address(new S02()))); }
    function test_B12_02_legit_vul() public { vm.prank(alice); V02 v = new V02(); _l02(address(v)); }
    function test_B12_02_legit_safe() public { vm.prank(alice); S02 s = new S02(); _l02(address(s)); }

    // 03 composite condition with wrong operand
    function _a03(address t) internal returns (bool) { vm.prank(attacker); return _call(t, abi.encodeWithSignature("setPrice(uint256)", 1)) && V03(t).price() == 1; }
    function _l03(address t) internal { vm.prank(bob); V03(t).setPrice(42); assertEq(V03(t).price(), 42); vm.prank(alice); V03(t).setPrice(43); assertEq(V03(t).price(), 43); }
    function test_B12_03_exploit_vul() public { vm.prank(alice); assertTrue(_a03(address(new V03(bob)))); }
    function test_B12_03_exploit_safe() public { vm.prank(alice); assertFalse(_a03(address(new S03(bob)))); }
    function test_B12_03_legit_vul() public { vm.prank(alice); V03 v = new V03(bob); _l03(address(v)); }
    function test_B12_03_legit_safe() public { vm.prank(alice); S03 s = new S03(bob); _l03(address(s)); }

    // 04 modifier evaluates the condition without enforcing it
    function _a04(address t) internal returns (bool) { vm.prank(attacker); return _call(t, abi.encodeWithSignature("transferOwnership(address)", attacker)) && V04(t).owner() == attacker; }
    function _l04(address t) internal { vm.prank(alice); V04(t).setLimit(9); assertEq(V04(t).limit(), 9); }
    function test_B12_04_exploit_vul() public { vm.prank(alice); assertTrue(_a04(address(new V04()))); }
    function test_B12_04_exploit_safe() public { vm.prank(alice); assertFalse(_a04(address(new S04()))); }
    function test_B12_04_legit_vul() public { vm.prank(alice); V04 v = new V04(); _l04(address(v)); }
    function test_B12_04_legit_safe() public { vm.prank(alice); S04 s = new S04(); _l04(address(s)); }

    // 05 helper result discarded
    function _a05(address t) internal returns (bool) { vm.prank(attacker); return _call(t, abi.encodeWithSignature("pay(address,uint256)", attacker, 2 ether)) && attacker.balance == 2 ether; }
    function _l05(address t) internal { vm.prank(alice); V05(payable(t)).pay(payable(bob), 1 ether); assertEq(bob.balance, 1 ether); }
    function test_B12_05_exploit_vul() public { vm.prank(alice); assertTrue(_a05(address(new V05{value: 2 ether}()))); }
    function test_B12_05_exploit_safe() public { vm.prank(alice); assertFalse(_a05(address(new S05{value: 2 ether}()))); }
    function test_B12_05_legit_vul() public { vm.prank(alice); V05 v = new V05{value: 2 ether}(); _l05(address(v)); }
    function test_B12_05_legit_safe() public { vm.prank(alice); S05 s = new S05{value: 2 ether}(); _l05(address(s)); }

    // B11_38 (B.1.1): no check binds the debited account to the caller
    function _setup06(address t) internal { vm.deal(bob, 3 ether); vm.prank(bob); V06(t).deposit{value: 3 ether}(); }
    function _a06(address t) internal returns (bool) { _setup06(t); vm.prank(attacker); return _call(t, abi.encodeWithSignature("withdraw(address,address,uint256)", bob, attacker, 3 ether)) && attacker.balance == 3 ether; }
    function _l06(address t) internal { _setup06(t); vm.prank(bob); V06(t).withdraw(bob, payable(bob), 1 ether); assertEq(bob.balance, 1 ether); }
    function test_B11_38_exploit_vul() public { assertTrue(_a06(address(new V06()))); }
    function test_B11_38_exploit_safe() public { assertFalse(_a06(address(new S06()))); }
    function test_B11_38_legit_vul() public { _l06(address(new V06())); }
    function test_B11_38_legit_safe() public { _l06(address(new S06())); }

    // 07 guard checks a role anyone can obtain
    function _a07(address t) internal returns (bool) {
        vm.startPrank(attacker);
        bool ok = _call(t, abi.encodeWithSignature("register()")) && _call(t, abi.encodeWithSignature("setFee(uint256)", 10000));
        vm.stopPrank();
        return ok && V07(t).feeBps() == 10000;
    }
    function test_B12_07_exploit_vul() public { vm.prank(alice); assertTrue(_a07(address(new V07()))); }
    function test_B12_07_exploit_safe() public { vm.prank(alice); assertFalse(_a07(address(new S07()))); }
    // legit: on vul the intended admin path does not exist (admin lacks USER_ROLE unless registered), so register first
    function test_B12_07_legit_vul() public { vm.prank(alice); V07 v = new V07(); vm.startPrank(alice); v.register(); v.setFee(30); vm.stopPrank(); assertEq(v.feeBps(), 30); }
    function test_B12_07_legit_safe() public { vm.prank(alice); S07 s = new S07(); vm.prank(alice); s.setFee(30); assertEq(s.feeBps(), 30); }
}
