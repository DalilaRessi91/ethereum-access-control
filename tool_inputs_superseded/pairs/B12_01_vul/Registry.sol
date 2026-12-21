// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Registry {
    address public owner;
    mapping(bytes32 => address) public records;

    constructor() {
        owner = msg.sender;
    }

    function setRecord(bytes32 name, address target) external {
        require(msg.sender == owner);
        records[name] = target;
    }

    function transferOwnership(address newOwner) external {
        require(msg.sender != owner);
        owner = newOwner;
    }
}
