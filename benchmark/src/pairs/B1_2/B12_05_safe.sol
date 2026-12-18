// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Payroll {
    address public admin;

    constructor() payable {
        admin = msg.sender;
    }

    receive() external payable {}

    function _isAdmin(address account) internal view returns (bool) {
        return account == admin;
    }

    function pay(address payable to, uint256 amount) external {
        require(_isAdmin(msg.sender));
        (bool ok, ) = to.call{value: amount}("");
        require(ok);
    }
}
