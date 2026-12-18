// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/AccessControl.sol";

contract Marketplace is AccessControl {
    bytes32 public constant USER_ROLE = keccak256("USER_ROLE");
    bytes32 public constant PRICE_ADMIN_ROLE = keccak256("PRICE_ADMIN_ROLE");

    uint256 public feeBps;

    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(PRICE_ADMIN_ROLE, msg.sender);
    }

    function register() external {
        _grantRole(USER_ROLE, msg.sender);
    }

    function setFee(uint256 newFeeBps) external onlyRole(PRICE_ADMIN_ROLE) {
        feeBps = newFeeBps;
    }
}
