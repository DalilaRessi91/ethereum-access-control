// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;
    address public implementation;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function upgradeTo(address newImplementation) external {
        require(msg.sender == owner);
        _setImplementation(newImplementation);
    }

    function _setImplementation(address newImplementation) internal {
        implementation = newImplementation;
    }

    fallback() external payable {
        (bool ok, bytes memory ret) = implementation.delegatecall(msg.data);
        require(ok);
        assembly { return(add(ret, 32), mload(ret)) }
    }
}
