// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Bridge {
    mapping(address => bool) public relayers;
    uint256 public threshold;
    mapping(address => uint256) public credited;
    bool private configured;

    function configure(address[] calldata relayers_, uint256 threshold_) external {
        require(!configured, "configured");
        configured = true;
        for (uint256 i = 0; i < relayers_.length; i++) {
            relayers[relayers_[i]] = true;
        }
        threshold = threshold_;
    }

    function credit(address to, uint256 amount) external {
        require(relayers[msg.sender], "not relayer");
        credited[to] += amount;
    }
}
