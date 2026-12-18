// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Governed {
    address public owner;
    uint256 public quorum;

    modifier onlyOwner() {
        require(msg.sender == owner, "not owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setQuorum(uint256 q) external onlyOwner {
        quorum = q;
    }

    function transferOwnership(address newOwner) external onlyOwner {
        owner = newOwner;
    }
}
