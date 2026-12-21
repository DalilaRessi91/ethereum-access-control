// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function pay(address to, uint256 amount) external {
        require(msg.sender == owner);
        _pay(to, amount);
    }

    function _pay(address to, uint256 amount) internal {
        (bool ok, ) = to.call{value: amount}("");
        require(ok);
    }
}
