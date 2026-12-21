// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function close(address to) external {
        require(msg.sender == owner);
        selfdestruct(payable(to));
    }
}
