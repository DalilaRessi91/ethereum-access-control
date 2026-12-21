// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RewardDistributor {
    address public owner;
    address[] public stakers;
    mapping(address => bool) public isStaker;
    mapping(address => uint256) public pending;
    uint256 public totalDistributed;

    constructor() payable {
        owner = msg.sender;
    }

    function join() external {
        require(!isStaker[msg.sender]);
        isStaker[msg.sender] = true;
        stakers.push(msg.sender);
    }

    // the owner credits a reward to every staker
    function distribute(uint256 perStaker) external {
        require(msg.sender == owner);
        for (uint256 i = 0; i < stakers.length; i++) {
            pending[stakers[i]] += perStaker;
            totalDistributed += perStaker;
        }
    }

    function claim() external {
        uint256 amount = pending[msg.sender];
        pending[msg.sender] = 0;
        payable(msg.sender).transfer(amount);
    }
}
