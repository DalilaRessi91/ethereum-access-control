// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.0;

contract Example {
    address private owner;
    uint private supply;

    constructor(address _owner) {

    }

    function initialize(address _owner) public {
        owner = _owner;
        supply = 0;
    }
}
