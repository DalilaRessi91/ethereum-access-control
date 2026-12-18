// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Treasury {
    address public owner;
    bool private initialized;

    function initialize(address owner_) external {
        require(!initialized, "initialized");
        initialized = true;
        owner = owner_;
    }

    function renounceOwnership() external {
        require(msg.sender == owner);
        owner = address(0);
    }

    receive() external payable {}

    function withdraw(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
