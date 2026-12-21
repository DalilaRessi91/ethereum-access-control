// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/AccessControl.sol";

contract Treasury is AccessControl {
    bytes32 public constant TREASURER_ROLE = keccak256("TREASURER_ROLE");
    bytes32 public constant OPERATOR_ROLE = keccak256("OPERATOR_ROLE");

    constructor() payable {
        _grantRole(TREASURER_ROLE, msg.sender);
        _setRoleAdmin(OPERATOR_ROLE, TREASURER_ROLE);
    }

    receive() external payable {}

    function addTreasurer(address account) external onlyRole(TREASURER_ROLE) {
        _grantRole(TREASURER_ROLE, account);
    }

    function pay(address payable to, uint256 amount) external onlyRole(TREASURER_ROLE) {
        to.transfer(amount);
    }
}
