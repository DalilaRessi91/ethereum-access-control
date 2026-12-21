// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "forge-std/Test.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract MockToken is ERC20 {
    constructor() ERC20("Mock", "MCK") {}
    function mint(address to, uint256 amount) external { _mint(to, amount); }
}

interface IFlashCallback { function flashCallback(uint256 fee, bytes calldata data) external; }

contract MockPool {
    MockToken public token;
    constructor(MockToken t) { token = t; }
    function flash(address recipient, uint256 amount, bytes calldata data) external {
        uint256 before = token.balanceOf(address(this));
        token.transfer(recipient, amount);
        IFlashCallback(msg.sender).flashCallback(1, data); // calls back the initiator, as Uniswap V3 does
        require(token.balanceOf(address(this)) >= before + 1, "not repaid");
    }
}

// Generic implementation used as a malicious upgrade / delegate target.
contract Hijack {
    function pwn() external {
        assembly { sstore(0, caller()) }
    }
    function drain(address payable to) external {
        to.transfer(address(this).balance);
    }
}

contract ACTest is Test {
    address internal alice = makeAddr("alice");      // legitimate owner / admin
    address internal bob = makeAddr("bob");          // legitimate user
    address internal attacker = makeAddr("attacker");

    function setUp() public virtual {
        vm.deal(alice, 100 ether);
    }

    function slotAddr(address c, uint256 slot) internal view returns (address) {
        return address(uint160(uint256(vm.load(c, bytes32(slot)))));
    }
}
