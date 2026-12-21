// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IERC20 {
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
}

contract Buyback {
    address public owner;
    IERC20 public immutable token;
    uint256 public price; // wei paid per token unit

    modifier onlyOwner() {
        require(msg.sender == owner);
        _;
    }

    constructor(IERC20 token_, uint256 price_) payable {
        owner = msg.sender;
        token = token_;
        price = price_;
    }

    function setAssetPrice(uint256 newPrice) external onlyOwner {
        price = newPrice;
    }

    function sell(uint256 amount) external {
        token.transferFrom(msg.sender, address(this), amount);
        payable(msg.sender).transfer(amount * price);
    }
}
