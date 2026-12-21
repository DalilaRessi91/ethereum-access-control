// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function transferOwnership(address newOwner) external {
        require(msg.sender == owner);
        _transferOwnership(newOwner);
    }

    function _transferOwnership(address newOwner) internal {
        owner = newOwner;
    }

    function sweep(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
