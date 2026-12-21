// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;
    address public operator;

    constructor(address operator_) payable {
        owner = msg.sender;
        operator = operator_;
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(!(msg.sender == owner || msg.sender == operator));
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
