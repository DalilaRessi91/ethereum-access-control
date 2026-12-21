// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    mapping(address => uint256) public balances;
    mapping(address => mapping(address => bool)) public approved;

    constructor() payable {
    }

    receive() external payable {}

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function approve(address operator, bool value) external {
        approved[msg.sender][operator] = value;
    }

    function withdraw(address account, address payable to, uint256 amount) external {
        require(!(account == msg.sender || approved[account][msg.sender]));
        balances[account] -= amount;
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
