// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Wallet {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function pay(address payable to, uint256 amount) external {
        require(owner == msg.sender);
        to.transfer(amount);
    }

    function close(address payable to) external {
        require(owner == msg.sender);
        selfdestruct(to);
    }
}
