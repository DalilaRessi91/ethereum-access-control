// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;
    bool public paused;
    mapping(address => uint256) public deposits;

    constructor() payable {
        owner = msg.sender;
        paused = true;
    }

    receive() external payable {}

    function unpause() external {
        require(msg.sender == owner);
        _unpause();
    }

    function _unpause() internal {
        paused = false;
    }

    function pause() external {
        require(msg.sender == owner);
        paused = true;
    }

    function deposit() external payable {
        deposits[msg.sender] += msg.value;
    }

    function withdrawDeposit(uint256 amount) external {
        require(!paused);
        deposits[msg.sender] -= amount;
        payable(msg.sender).transfer(amount);
    }
}
