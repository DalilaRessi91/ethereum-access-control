// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Club {
    address public admin;
    address[] public members;
    mapping(address => bool) public isMember;

    constructor() {
        admin = msg.sender;
    }

    function join() external {
        require(!isMember[msg.sender]);
        isMember[msg.sender] = true;
        members.push(msg.sender);
    }

    function banAll() external {
        require(msg.sender == admin);
        for (uint256 i = 0; i < members.length; i++) {
            isMember[members[i]] = false;
        }
        delete members;
    }
}
