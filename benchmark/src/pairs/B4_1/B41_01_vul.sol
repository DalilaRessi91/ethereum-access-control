// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RewardPool {
    address public owner;
    bool private initialized;

    function initialize(address owner_) external {
        require(!initialized);
        initialized = true;
        owner = owner_;
    }

    receive() external payable {}

    function sweep(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
