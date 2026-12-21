// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/Ownable.sol";

contract RewardsDistributor is Ownable {
    uint256 public rewardPerBlock;
    mapping(address => uint256) public stakedBlock;
    mapping(address => uint256) public stakedAmount;

    constructor() payable {
        rewardPerBlock = 1 gwei;
    }

    receive() external payable {}

    function setRewardPerBlock(uint256 newRate) external onlyOwner {
        rewardPerBlock = newRate;
    }

    function stake() external payable {
        require(msg.value > 0);
        stakedAmount[_msgSender()] += msg.value;
        stakedBlock[_msgSender()] = block.number;
    }

    function claim() external {
        uint256 since = stakedBlock[_msgSender()];
        require(since != 0);
        stakedBlock[_msgSender()] = block.number;
        payable(_msgSender()).transfer((block.number - since) * rewardPerBlock * stakedAmount[_msgSender()] / 1 ether);
    }
}
