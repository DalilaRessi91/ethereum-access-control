// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.0;

contract Example {
    address private owner;

    function privileged() public {
        require(msg.sender != owner);

        owner = msg.sender;
    }
}
