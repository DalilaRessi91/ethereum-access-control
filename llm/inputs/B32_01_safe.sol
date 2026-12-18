// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract GameToken {
    address public owner;
    mapping(address => uint256) public balanceOf;
    uint256 public totalSupply;

    constructor() {
        owner = msg.sender;
    }

    function reward(address player, uint256 amount) external {
        require(msg.sender == owner);
        _mint(player, amount);
    }

    function _mint(address to, uint256 amount) internal {
        balanceOf[to] += amount;
        totalSupply += amount;
    }
}
