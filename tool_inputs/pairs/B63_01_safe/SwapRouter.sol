// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract SwapRouter {
    address public owner;
    mapping(address => bool) public dexes;

    constructor() {
        owner = msg.sender;
    }

    function setDex(address dex, bool enabled) external {
        require(msg.sender == owner);
        dexes[dex] = enabled;
    }

    function swap(IERC20 tokenIn, uint256 amountIn, address dex, bytes calldata data) external {
        require(dexes[dex]);
        tokenIn.transferFrom(msg.sender, address(this), amountIn);
        tokenIn.approve(dex, amountIn);
        (bool ok, ) = dex.call(data);
        require(ok);
    }
}
