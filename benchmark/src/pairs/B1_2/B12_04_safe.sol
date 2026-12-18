// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Ownable2 {
    address public owner;
    uint256 public limit;

    modifier onlyOwner() {
        require(msg.sender == owner);
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setLimit(uint256 newLimit) external onlyOwner {
        limit = newLimit;
    }

    function transferOwnership(address newOwner) external onlyOwner {
        owner = newOwner;
    }
}
