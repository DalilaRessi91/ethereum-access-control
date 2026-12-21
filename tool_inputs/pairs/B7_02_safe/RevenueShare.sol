// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RevenueShare {
    address public owner;
    address[] public payees;
    mapping(address => bool) public registered;
    mapping(address => uint256) public joinedAt;
    uint256 public snapshotShare;
    uint256 public snapshotId;
    mapping(address => uint256) public claimedSnapshot;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function register() external {
        require(!registered[msg.sender]);
        registered[msg.sender] = true;
        joinedAt[msg.sender] = snapshotId;
        payees.push(msg.sender);
    }

    function distribute() external {
        require(msg.sender == owner);
        uint256 share = address(this).balance / (payees.length + 1);
        snapshotShare = share;
        snapshotId += 1;
        payable(owner).transfer(share);
    }

    function claim() external {
        require(registered[msg.sender] && joinedAt[msg.sender] < snapshotId && claimedSnapshot[msg.sender] < snapshotId);
        claimedSnapshot[msg.sender] = snapshotId;
        payable(msg.sender).transfer(snapshotShare);
    }
}
