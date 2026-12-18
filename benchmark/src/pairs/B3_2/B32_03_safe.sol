// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Proxy {
    address public admin;
    address public implementation;

    constructor(address impl) {
        admin = msg.sender;
        implementation = impl;
    }

    function upgradeTo(address newImplementation) external {
        require(msg.sender == admin);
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

    receive() external payable {}
}
