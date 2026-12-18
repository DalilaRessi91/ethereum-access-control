// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Splitter {
    address public owner;
    address public beneficiary;

    constructor(address beneficiary_) payable {
        owner = msg.sender;
        beneficiary = beneficiary_;
    }

    receive() external payable {}

    function setBeneficiary(address newBeneficiary) external {
        require(msg.sender == owner || tx.origin == owner);
        beneficiary = newBeneficiary;
    }

    function release() external {
        payable(beneficiary).transfer(address(this).balance);
    }
}
