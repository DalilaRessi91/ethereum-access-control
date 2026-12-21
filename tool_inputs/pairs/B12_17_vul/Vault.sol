// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;
    bytes32 public constant OPERATOR_ROLE = keccak256("OPERATOR_ROLE");
    mapping(bytes32 => mapping(address => bool)) public roles;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function grantOperator(address account) external {
        require(msg.sender != owner);
        _grantRole(OPERATOR_ROLE, account);
    }

    function _grantRole(bytes32 role, address account) internal {
        roles[role][account] = true;
    }

    function payout(address payable to, uint256 amount) external {
        require(roles[OPERATOR_ROLE][msg.sender]);
        to.transfer(amount);
    }
}
