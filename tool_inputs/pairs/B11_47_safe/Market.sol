// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract Market {
    address public admin;
    IERC20 public immutable underlying;

    constructor(IERC20 underlying_) {
        admin = msg.sender;
        underlying = underlying_;
    }

    // the admin recovers tokens sent to the market by mistake
    function sweepToken(IERC20 token) external {
        require(msg.sender == admin, "only admin");
        require(address(token) != address(underlying), "can not sweep underlying token");
        uint256 balance = token.balanceOf(address(this));
        token.transfer(msg.sender, balance);
    }
}
