// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Custody {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(address account, address payable to, uint256 amount) external {
        require(account == msg.sender);
        require(balances[account] >= amount);
        balances[account] -= amount;
        to.transfer(amount);
    }
}
