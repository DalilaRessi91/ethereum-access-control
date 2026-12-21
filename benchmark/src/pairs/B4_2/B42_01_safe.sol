// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Staking {
    address public owner;
    uint256 public rewardRate;
    bool private initialized;

    constructor(address owner_, uint256 rate) {
        initialize(owner_, rate);
    }

    function initialize(address owner_, uint256 rate) public {
        require(!initialized);
        initialized = true;
        owner = owner_;
        rewardRate = rate;
    }

    receive() external payable {}

    function emergencyWithdraw(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
