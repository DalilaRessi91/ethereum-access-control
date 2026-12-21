// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

contract Zap {
    IERC20 public immutable token;

    constructor(IERC20 token_) {
        token = token_;
    }

    function deposit(uint256 amount, address target, bytes calldata data) external {
        require(target != address(token));
        token.transferFrom(msg.sender, address(this), amount);
        (bool ok, ) = target.call(data);
        require(ok);
    }
}
