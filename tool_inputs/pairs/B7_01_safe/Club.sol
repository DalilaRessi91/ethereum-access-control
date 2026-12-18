// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Club {
    address public admin;
    uint256 public epoch;
    mapping(address => uint256) private memberEpoch;

    constructor() {
        admin = msg.sender;
        epoch = 1;
    }

    function isMember(address account) public view returns (bool) {
        return memberEpoch[account] == epoch;
    }

    function join() external {
        require(!isMember(msg.sender));
        memberEpoch[msg.sender] = epoch;
    }

    function banAll() external {
        require(msg.sender == admin);
        epoch += 1;
    }
}
