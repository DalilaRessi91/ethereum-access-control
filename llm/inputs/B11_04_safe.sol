// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract FeeVault {
    address public owner;
    address public feeRecipient;
    uint256 public fees;

    modifier onlyOwner() {
        require(msg.sender == owner, "not owner");
        _;
    }

    constructor(address recipient) {
        owner = msg.sender;
        feeRecipient = recipient;
    }

    function deposit() external payable {
        fees += msg.value / 100;
    }

    function setFeeRecipient(address recipient) external onlyOwner {
        feeRecipient = recipient;
    }

    function collectFees() external onlyOwner {
        uint256 amount = fees;
        fees = 0;
        payable(feeRecipient).transfer(amount);
    }
}
