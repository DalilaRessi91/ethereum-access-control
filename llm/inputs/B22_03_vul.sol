// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract SavingsPool {
    mapping(address => uint256) public balanceOf;

    function deposit() external payable {
        balanceOf[tx.origin] += msg.value;
    }

    function withdraw(uint256 amount) external {
        balanceOf[msg.sender] -= amount;
        payable(msg.sender).transfer(amount);
    }
}
