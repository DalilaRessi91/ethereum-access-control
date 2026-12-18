// SPDX-License-Identifier: MIT

pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";

contract Example is AccessControl {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant ROLEADDER_ROLE = keccak256("ROLEADDER_ROLE");

    mapping (bytes32 => address[]) private members;

    constructor() {
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(ROLEADDER_ROLE, msg.sender);
    }

    function addMember(address account, bytes32 role) external onlyRole(ROLEADDER_ROLE) {
        grantRole(role, account);
        members[role].push(account);
    }

    function revokeAll(bytes32 role) external onlyRole(ADMIN_ROLE) {
        address[] storage roleMembers = members[role];
        for (uint256 i = 0; i < roleMembers.length; ++i) {
            if (hasRole(role, roleMembers[i])) {
                revokeRole(role, roleMembers[i]);
            }
        }
    }
}
