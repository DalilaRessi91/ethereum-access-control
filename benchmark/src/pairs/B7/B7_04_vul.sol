// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/AccessControl.sol";

contract Guild is AccessControl {
    bytes32 public constant MEMBER_ROLE = keccak256("MEMBER_ROLE");
    address[] public members;

    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
    }

    function join() external {
        require(!hasRole(MEMBER_ROLE, msg.sender));
        _grantRole(MEMBER_ROLE, msg.sender);
        members.push(msg.sender);
    }

    function revokeAll() external onlyRole(DEFAULT_ADMIN_ROLE) {
        for (uint256 i = 0; i < members.length; i++) {
            _revokeRole(MEMBER_ROLE, members[i]);
        }
        delete members;
    }
}
