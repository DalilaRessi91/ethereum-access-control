// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RewardPool {
    address public owner;

    constructor(address owner_) {
        owner = owner_;
    }

    receive() external payable {}

    function sweep(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
