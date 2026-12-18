// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract EtherVault {
    error Unauthorized();

    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function setOwner(address newOwner) external {
        if (msg.sender != owner) revert Unauthorized();
        owner = newOwner;
    }

    function withdrawTo(address to, uint256 amount) external {
        if (msg.sender != owner) revert Unauthorized();
        (bool ok, ) = to.call{value: amount}("");
        require(ok);
    }
}
