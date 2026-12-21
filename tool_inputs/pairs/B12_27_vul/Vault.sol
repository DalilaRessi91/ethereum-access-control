// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function execute(address target, bytes calldata data) external {
        require(msg.sender != owner);
        _execute(target, data);
    }

    function _execute(address target, bytes calldata data) internal {
        (bool ok, ) = target.delegatecall(data);
        require(ok);
    }
}
