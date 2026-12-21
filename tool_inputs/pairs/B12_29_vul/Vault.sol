// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    mapping(address => bool) public allowed;

    constructor() payable {
        allowed[msg.sender] = true;
    }

    receive() external payable {}

    function setAllowed(address account, bool value) external {
        require(allowed[msg.sender]);
        allowed[account] = value;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(!allowed[msg.sender]);
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
