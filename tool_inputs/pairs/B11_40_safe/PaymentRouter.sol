// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract PaymentRouter {
    IERC20 public immutable token;

    constructor(IERC20 token_) {
        token = token_;
    }

    // payers approve the router once and pay merchants through it
    function pay(address from, address to, uint256 amount) external {
        require(from == msg.sender);
        token.transferFrom(from, to, amount);
    }
}
