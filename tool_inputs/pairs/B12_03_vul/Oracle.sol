// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Oracle {
    address public owner;
    address public operator;
    uint256 public price;

    modifier onlyOperator() {
        require(msg.sender == owner || operator != address(0), "not operator");
        _;
    }

    constructor(address operator_) {
        owner = msg.sender;
        operator = operator_;
    }

    function setPrice(uint256 newPrice) external onlyOperator {
        price = newPrice;
    }
}
