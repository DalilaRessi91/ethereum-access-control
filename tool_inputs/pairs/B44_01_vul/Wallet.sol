// SPDX-License-Identifier: MIT
pragma solidity 0.4.24;

contract Wallet {
    address public owner;

    function Walet() public payable {
        owner = msg.sender;
    }

    function() public payable {}

    function withdraw() public {
        require(msg.sender == owner);
        msg.sender.transfer(address(this).balance);
    }
}
