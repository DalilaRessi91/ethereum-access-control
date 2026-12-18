// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.4.22;

contract MyContract {
    address private owner;

    function MyContrac(address _owner) public {
        owner = _owner;
    }
}
