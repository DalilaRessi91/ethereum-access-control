// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RebalancePool {
    uint256 private reserve;
    uint256 public constant TARGET = 10 ether;
    mapping(address => uint256) private rewards;
    mapping(address => uint256) private earnedAt;

    receive() external payable {}

    function deposit() external payable {
        reserve += msg.value;
    }

    function rebalance() external payable {
        require(msg.value == 0.01 ether);
        if (reserve > TARGET) {
            reserve = TARGET;
            rewards[msg.sender] += 1 ether;
            earnedAt[msg.sender] = block.number;
        }
    }

    function claim() external {
        require(rewards[msg.sender] > 0 && block.number > earnedAt[msg.sender]);
        uint256 amount = rewards[msg.sender];
        rewards[msg.sender] = 0;
        payable(msg.sender).transfer(amount);
    }
}
