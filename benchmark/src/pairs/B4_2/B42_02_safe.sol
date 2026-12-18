// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Token {
    bool public initialized;
    address public minter;
    mapping(address => uint256) public balanceOf;

    function init(address minter_, uint256 supply) external {
        require(!initialized, "already initialized");
        initialized = true;
        minter = minter_;
        balanceOf[minter_] = supply;
    }

    function mint(address to, uint256 amount) external {
        require(msg.sender == minter);
        balanceOf[to] += amount;
    }
}
