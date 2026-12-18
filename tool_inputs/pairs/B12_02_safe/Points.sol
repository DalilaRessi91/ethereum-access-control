// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Points {
    event Unauthorized(address caller);

    address public owner;
    mapping(address => uint256) public balanceOf;
    uint256 public totalSupply;

    constructor() {
        owner = msg.sender;
    }

    function mint(address to, uint256 amount) external {
        if (msg.sender != owner) {
            emit Unauthorized(msg.sender);
            revert();
        }
        balanceOf[to] += amount;
        totalSupply += amount;
    }
}
