// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract PausableBank {
    mapping(address => bool) public guardians;
    mapping(address => uint256) public balances;
    bool public paused;

    constructor() {
        guardians[msg.sender] = true;
    }

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(!paused, "paused");
        balances[msg.sender] -= amount;
        payable(msg.sender).transfer(amount);
    }

    function pause() external {
        require(guardians[msg.sender], "not guardian");
        paused = true;
    }

    function unpause() external {
        require(guardians[msg.sender], "not guardian");
        paused = false;
    }
}
