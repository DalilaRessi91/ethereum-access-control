// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract WithdrawalQueue {
    struct Request {
        address account;
        uint256 amount;
    }

    address public operator;
    Request[] public queue;
    uint256 public next;
    mapping(address => uint256) public deposits;

    constructor() {
        operator = msg.sender;
    }

    function deposit() external payable {
        deposits[msg.sender] += msg.value;
    }

    function requestWithdrawal(uint256 amount) external {
        require(deposits[msg.sender] >= amount);
        deposits[msg.sender] -= amount;
        queue.push(Request(msg.sender, amount));
    }

    function processQueue(uint256 maxItems) external {
        require(msg.sender == operator);
        uint256 end = next + maxItems;
        if (end > queue.length) end = queue.length;
        for (uint256 i = next; i < end; i++) {
            (bool ok, ) = payable(queue[i].account).call{value: queue[i].amount, gas: 2300}("");
            if (!ok) deposits[queue[i].account] += queue[i].amount;
        }
        next = end;
    }
}
