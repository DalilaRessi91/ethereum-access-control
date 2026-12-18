// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
}

interface IPool {
    function flash(address recipient, uint256 amount, bytes calldata data) external;
}

contract FlashBorrower {
    address public owner;
    address public pool;
    IERC20 public token;

    constructor(address pool_, IERC20 token_) {
        owner = msg.sender;
        pool = pool_;
        token = token_;
    }

    function borrow(uint256 amount) external {
        require(msg.sender == owner);
        IPool(pool).flash(address(this), amount, abi.encode(amount));
    }

    function flashCallback(uint256 fee, bytes calldata data) external {
        require(msg.sender == pool);
        uint256 amount = abi.decode(data, (uint256));
        token.transfer(msg.sender, amount + fee);
    }
}
