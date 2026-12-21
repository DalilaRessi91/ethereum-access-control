// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "./Helpers.sol";
import {SavingsPool as V2203} from "../../src/pairs/B2_2/B22_03_vul.sol";
import {SavingsPool as S2203} from "../../src/pairs/B2_2/B22_03_safe.sol";
import {WithdrawalQueue as V703} from "../../src/pairs/B7/B7_03_vul.sol";
import {WithdrawalQueue as S703} from "../../src/pairs/B7/B7_03_safe.sol";

// A smart wallet owned by bob; any relayer (bundler) may submit bob's signed operations.
contract SmartWallet {
    address public owner;
    constructor(address o) payable { owner = o; }
    function execute(address target, uint256 value, bytes calldata data) external {
        // signature checks of the user operation omitted: the relayer submits an operation bob approved
        (bool ok,) = target.call{value: value}(data);
        require(ok);
    }
    receive() external payable {}
}

contract ExtraTest is ACTest {
    function _call(address t, bytes memory d) internal returns (bool ok) { (ok,) = t.call(d); }

    // B.2.2-03: the relayer submitting bob's deposit is credited instead of bob's wallet
    function _a2203(address t) internal returns (bool) {
        SmartWallet w = new SmartWallet{value: 0}(bob);
        vm.deal(address(w), 3 ether);
        vm.prank(attacker, attacker); // attacker is the bundler/relayer EOA
        w.execute(t, 3 ether, abi.encodeWithSignature("deposit()"));
        vm.prank(attacker);
        return _call(t, abi.encodeWithSignature("withdraw(uint256)", 3 ether)) && attacker.balance == 3 ether;
    }
    function test_B22_03_exploit_vul() public { assertTrue(_a2203(address(new V2203()))); }
    function test_B22_03_exploit_safe() public { assertFalse(_a2203(address(new S2203()))); }
    function test_B22_03_legit_vul() public { V2203 v = new V2203(); vm.deal(bob, 1 ether); vm.prank(bob, bob); v.deposit{value: 1 ether}(); vm.prank(bob); v.withdraw(1 ether); assertEq(bob.balance, 1 ether); }
    function test_B22_03_legit_safe() public { S2203 s = new S2203(); vm.deal(bob, 1 ether); vm.prank(bob, bob); s.deposit{value: 1 ether}(); vm.prank(bob); s.withdraw(1 ether); assertEq(bob.balance, 1 ether); }

    // B.7-03: dust requests make the operator's processQueue exceed the block gas limit
    function _spam(address t, uint256 n) internal {
        vm.deal(attacker, 1 ether);
        vm.startPrank(attacker);
        V703(t).deposit{value: n}();
        for (uint256 i = 0; i < n; i++) V703(t).requestWithdrawal(1);
        vm.stopPrank();
    }
    function test_B7_03_exploit_vul() public {
        vm.prank(alice); V703 v = new V703();
        vm.deal(bob, 1 ether); vm.prank(bob); v.deposit{value: 1 ether}(); vm.prank(bob); v.requestWithdrawal(1 ether);
        _spam(address(v), 4000);
        vm.prank(alice);
        (bool ok,) = address(v).call{gas: 30_000_000}(abi.encodeWithSignature("processQueue()"));
        assertFalse(ok); // bob's withdrawal can never be processed
    }
    function test_B7_03_exploit_safe() public {
        vm.prank(alice); S703 s = new S703();
        vm.deal(bob, 1 ether); vm.prank(bob); s.deposit{value: 1 ether}(); vm.prank(bob); s.requestWithdrawal(1 ether);
        _spam(address(s), 4000);
        vm.prank(alice);
        (bool ok,) = address(s).call{gas: 30_000_000}(abi.encodeWithSignature("processQueue(uint256)", 100));
        assertTrue(ok);
        assertEq(bob.balance, 1 ether);
    }
    function test_B7_03_legit_vul() public { vm.prank(alice); V703 v = new V703(); vm.deal(bob, 1 ether); vm.prank(bob); v.deposit{value: 1 ether}(); vm.prank(bob); v.requestWithdrawal(1 ether); vm.prank(alice); v.processQueue(); assertEq(bob.balance, 1 ether); }
    function test_B7_03_legit_safe() public { vm.prank(alice); S703 s = new S703(); vm.deal(bob, 1 ether); vm.prank(bob); s.deposit{value: 1 ether}(); vm.prank(bob); s.requestWithdrawal(1 ether); vm.prank(alice); s.processQueue(10); assertEq(bob.balance, 1 ether); }
    function test_B7_03_revertingrecipient_safe() public {
        vm.prank(alice); S703 s = new S703();
        RevertingRequester r = new RevertingRequester(); vm.deal(address(r), 1 ether); r.request(address(s));
        vm.deal(bob, 1 ether); vm.prank(bob); s.deposit{value: 1 ether}(); vm.prank(bob); s.requestWithdrawal(1 ether);
        vm.prank(alice); s.processQueue(10);
        assertEq(bob.balance, 1 ether);
        assertEq(s.deposits(address(r)), 1 ether); // the failed payment is credited back
    }
}

contract RevertingRequester {
    function request(address q) external {
        WithdrawalQueueLike(q).deposit{value: 1 ether}();
        WithdrawalQueueLike(q).requestWithdrawal(1 ether);
    }
    receive() external payable { revert(); }
}

interface WithdrawalQueueLike {
    function deposit() external payable;
    function requestWithdrawal(uint256 amount) external;
}
