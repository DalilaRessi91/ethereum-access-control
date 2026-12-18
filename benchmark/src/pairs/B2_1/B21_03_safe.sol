// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Coupon {
    mapping(address => bool) public admins;
    mapping(address => uint256) public balanceOf;

    constructor() {
        admins[msg.sender] = true;
    }

    function mint(address to, uint256 amount) external {
        require(admins[msg.sender], "not admin");
        balanceOf[to] += amount;
    }
}
