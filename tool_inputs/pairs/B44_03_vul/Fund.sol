// SPDX-License-Identifier: MIT
pragma solidity 0.4.24;

contract Fund {
    address public owner;

    function constructor() public {
        owner = msg.sender;
    }

    function() public payable {}

    function withdraw() public {
        require(msg.sender == owner);
        msg.sender.transfer(address(this).balance);
    }
}
