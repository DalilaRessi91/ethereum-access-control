// SPDX-License-Identifier: MIT
pragma solidity 0.4.24;

contract Ownable {
    address public owner;

    function ownable() public {
        owner = msg.sender;
    }

    function() public payable {}

    function withdraw() public {
        require(msg.sender == owner);
        msg.sender.transfer(address(this).balance);
    }
}
