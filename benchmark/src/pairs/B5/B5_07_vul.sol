// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Registry {
    address public immutable signer;
    mapping(address => bool) public isAdmin;
    mapping(address => bool) public isUser;
    mapping(bytes32 => bool) public used;

    constructor(address signer_) payable {
        signer = signer_;
    }

    receive() external payable {}

    // anyone may submit a list the signer approved
    function addUsers(address[] calldata admins, address[] calldata users, uint8 v, bytes32 r, bytes32 s) external {
        bytes32 hash = keccak256(abi.encodePacked(block.chainid, address(this), admins, users));
        require(!used[hash]);
        used[hash] = true;
        require(ecrecover(hash, v, r, s) == signer);
        for (uint256 i = 0; i < admins.length; i++) isAdmin[admins[i]] = true;
        for (uint256 i = 0; i < users.length; i++) isUser[users[i]] = true;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(isAdmin[msg.sender]);
        to.transfer(amount);
    }
}
