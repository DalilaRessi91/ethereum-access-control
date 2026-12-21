// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

interface IPool {
    function swap(address recipient, int256 amount, bytes calldata data) external;
}

contract Swapper {
    address public immutable owner;
    address public immutable pool;
    IERC20 public immutable tokenIn;

    constructor(address pool_, IERC20 tokenIn_) {
        owner = msg.sender;
        pool = pool_;
        tokenIn = tokenIn_;
    }

    function swap(int256 amount) external {
        require(msg.sender == owner);
        IPool(pool).swap(address(this), amount, "");
    }

    // the pool calls back for the tokens it is owed
    function uniswapV3SwapCallback(int256 amount0Delta, int256, bytes calldata) external {
        require(msg.sender == pool);
        if (amount0Delta > 0) tokenIn.transfer(msg.sender, uint256(amount0Delta));
    }
}
