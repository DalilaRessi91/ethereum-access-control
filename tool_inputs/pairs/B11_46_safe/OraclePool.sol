// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

struct SwapRequest {
    uint256 lastChangeBlock;
    uint256 amount;
}

contract OraclePool {
    address public immutable vault;
    IERC20 public immutable token;
    uint256 public price = 1; // wei per token unit, from the last swap
    uint256 public lastBlock;

    constructor(address vault_, IERC20 token_) payable {
        vault = vault_;
        token = token_;
    }

    // swap hook, called by the vault with the pool's current reserves
    function onSwap(SwapRequest calldata request, uint256 reservesIn, uint256 reservesOut) external returns (uint256) {
        require(msg.sender == address(vault), "only vault");
        _updateOracle(request.lastChangeBlock, reservesIn, reservesOut);
        return request.amount * reservesOut / reservesIn;
    }

    function _updateOracle(uint256 lastChangeBlock, uint256 reservesIn, uint256 reservesOut) internal {
        lastBlock = lastChangeBlock;
        price = reservesOut / reservesIn;
    }

    // redeems tokens at the oracle price
    function redeem(uint256 amount) external {
        token.transferFrom(msg.sender, address(this), amount);
        payable(msg.sender).transfer(amount * price);
    }
}
