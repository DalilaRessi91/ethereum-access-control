// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.0;

contract Example {
    address private owner;
    uint private supply;

    constructor(address _owner) {
        supply = 0;

    }

    function setOwner(address a) public {
        require(msg.sender == owner);
        owner = a;
    }
}
