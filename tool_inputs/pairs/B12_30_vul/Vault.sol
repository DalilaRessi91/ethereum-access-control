// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant TREASURER_ROLE = keccak256("TREASURER_ROLE");
    mapping(bytes32 => mapping(address => bool)) public roles;

    constructor() payable {
        roles[ADMIN_ROLE][msg.sender] = true;
        roles[TREASURER_ROLE][msg.sender] = true;
    }

    receive() external payable {}

    function grantRole(bytes32 role, address account) external {
        require(roles[ADMIN_ROLE][msg.sender]);
        roles[role][account] = true;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(!roles[TREASURER_ROLE][msg.sender]);
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
