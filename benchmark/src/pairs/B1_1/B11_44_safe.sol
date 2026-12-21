// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract RebateHook {
    uint256 public constant REBATE = 1e18;
    address public immutable poolManager;
    IERC20 public immutable rewardToken;

    modifier onlyPoolManager() {
        require(msg.sender == poolManager);
        _;
    }

    constructor(address poolManager_, IERC20 rewardToken_) {
        poolManager = poolManager_;
        rewardToken = rewardToken_;
    }

    // called by the pool manager before every swap: pays the swapper a rebate
    function beforeSwap(address sender, bytes calldata) external onlyPoolManager returns (bytes4) {
        rewardToken.transfer(sender, REBATE);
        return this.beforeSwap.selector;
    }
}
