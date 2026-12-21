// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function _isAuthorized(address account) internal view returns (bool) {
        return account == owner;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(!_isAuthorized(msg.sender));
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
