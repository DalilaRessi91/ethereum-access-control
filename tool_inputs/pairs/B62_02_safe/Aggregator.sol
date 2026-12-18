// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function transfer(address to, uint256 amount) external returns (bool);
}

contract Aggregator {
    address public owner;
    mapping(address => bool) public adapters;

    constructor() {
        owner = msg.sender;
    }

    function setAdapter(address adapter, bool enabled) external {
        require(msg.sender == owner);
        adapters[adapter] = enabled;
    }

    function swap(address adapter, IERC20 tokenIn, uint256 amountIn, bytes calldata data) external {
        require(adapters[adapter]);
        tokenIn.transferFrom(msg.sender, address(this), amountIn);
        (bool ok, ) = adapter.delegatecall(data);
        require(ok);
    }
}
