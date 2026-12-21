// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RewardDistributor {
    address public owner;
    address[] public stakers;
    mapping(address => bool) public isStaker;
    mapping(address => uint256) private claimedIndex;
    uint256 public rewardIndex;

    constructor() payable {
        owner = msg.sender;
    }

    function join() external {
        require(!isStaker[msg.sender]);
        isStaker[msg.sender] = true;
        stakers.push(msg.sender);
        claimedIndex[msg.sender] = rewardIndex;
    }

    // the owner credits a reward to every staker
    function distribute(uint256 perStaker) external {
        require(msg.sender == owner);
        rewardIndex += perStaker;
    }

    function pending(address account) public view returns (uint256) {
        if (!isStaker[account]) return 0;
        return rewardIndex - claimedIndex[account];
    }

    function claim() external {
        uint256 amount = pending(msg.sender);
        claimedIndex[msg.sender] = rewardIndex;
        payable(msg.sender).transfer(amount);
    }
}
