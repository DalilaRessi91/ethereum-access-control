// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RevenueShare {
    address public owner;
    address[] public payees;
    mapping(address => bool) public registered;

    event PaymentFailed(address payee);

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function register() external {
        require(!registered[msg.sender]);
        registered[msg.sender] = true;
        payees.push(msg.sender);
    }

    function distribute() external {
        require(msg.sender == owner);
        uint256 share = address(this).balance / (payees.length + 1);
        for (uint256 i = 0; i < payees.length; i++) {
            (bool ok, ) = payable(payees[i]).call{value: share, gas: 2300}("");
            if (!ok) emit PaymentFailed(payees[i]);
        }
        payable(owner).transfer(address(this).balance);
    }
}
