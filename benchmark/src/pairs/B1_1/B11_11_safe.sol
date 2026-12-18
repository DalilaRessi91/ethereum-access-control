// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

contract StakingPool {
    IERC20 public immutable token;
    mapping(address => uint256) public staked;

    constructor(IERC20 token_) {
        token = token_;
    }

    function stakeFor(address from, uint256 amount) external {
        require(from == msg.sender);
        token.transferFrom(from, address(this), amount);
        staked[msg.sender] += amount;
    }
}
