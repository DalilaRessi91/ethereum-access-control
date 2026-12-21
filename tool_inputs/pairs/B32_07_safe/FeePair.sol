// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract FeePair {
    IERC20 public immutable token;
    address public immutable fees;
    mapping(address => uint256) public deposits;

    constructor(IERC20 token_, address fees_) {
        token = token_;
        fees = fees_;
    }

    // liquidity providers deposit; each deposit pays a 1% protocol fee
    function deposit(uint256 amount) external {
        token.transferFrom(msg.sender, address(this), amount);
        uint256 fee = amount / 100;
        _transferFeesSupportingTaxTokens(address(token), fee);
        deposits[msg.sender] += amount - fee;
    }

    function withdraw(uint256 amount) external {
        deposits[msg.sender] -= amount;
        token.transfer(msg.sender, amount);
    }

    // used to transfer fees when accruing them
    function _transferFeesSupportingTaxTokens(address token_, uint256 amount) internal returns (uint256) {
        if (amount == 0) {
            return 0;
        }
        uint256 balanceBefore = IERC20(token_).balanceOf(fees);
        IERC20(token_).transfer(fees, amount);
        return IERC20(token_).balanceOf(fees) - balanceBefore;
    }
}
