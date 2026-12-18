// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Escrow {
    address public owner;
    address public pendingOwner;

    constructor() payable {
        owner = msg.sender;
    }

    function proposeOwner(address candidate) external {
        require(msg.sender == owner);
        pendingOwner = candidate;
    }

    function acceptOwnership() external {
        require(msg.sender == pendingOwner);
        _transferOwnership(msg.sender);
    }

    function _transferOwnership(address newOwner) internal {
        owner = newOwner;
        pendingOwner = address(0);
    }

    function release(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
