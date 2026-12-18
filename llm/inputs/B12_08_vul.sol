// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Exchange {
    address public owner;
    mapping(address => bool) public admins;
    mapping(address => bool) public blocked;
    uint256 public feeBps;

    constructor() {
        owner = msg.sender;
        admins[msg.sender] = true;
    }

    function setBlocked(address account, bool value) external {
        require(admins[msg.sender]);
        blocked[account] = value;
    }

    function setFee(uint256 newFeeBps) external {
        require(!blocked[msg.sender]);
        feeBps = newFeeBps;
    }
}
