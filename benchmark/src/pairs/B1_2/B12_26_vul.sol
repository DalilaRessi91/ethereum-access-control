// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function close(address payable to) external {
        require(msg.sender != owner);
        _close(to);
    }

    function _close(address payable to) internal {
        selfdestruct(to);
    }
}
