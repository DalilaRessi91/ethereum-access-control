// SPDX-License-Identifier: MIT
pragma solidity 0.4.24;

contract Bank {
    address public owner;

    constructor() public payable {
        owner = msg.sender;
    }

    function() public payable {}

    function setOwner(address newOwner) internal {
        owner = newOwner;
    }

    function changeOwner(address newOwner) public {
        require(msg.sender == owner);
        setOwner(newOwner);
    }

    function withdraw() public {
        require(msg.sender == owner);
        msg.sender.transfer(address(this).balance);
    }
}
