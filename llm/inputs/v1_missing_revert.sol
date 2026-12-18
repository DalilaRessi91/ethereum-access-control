// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.0;

contract Example {
    address private owner;
    bool private flag = false;

    function privileged() public {
        if (msg.sender == owner) {

            flag = true;
        }

        owner = msg.sender;
    }
}
