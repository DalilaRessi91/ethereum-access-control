// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Staking {
    address public owner;
    uint256 public rewardRate;

    constructor(address owner_, uint256 rate) {
        initialize(owner_, rate);
    }

    function initialize(address owner_, uint256 rate) public {
        owner = owner_;
        rewardRate = rate;
    }

    receive() external payable {}

    function emergencyWithdraw(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
