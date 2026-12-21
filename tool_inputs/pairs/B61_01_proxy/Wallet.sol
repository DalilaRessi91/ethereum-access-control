// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Wallet {
    address public owner;
    address public immutable walletLibrary;

    constructor(address lib, address owner_) payable {
        walletLibrary = lib;
        owner = owner_;
    }

    receive() external payable {}

    fallback() external payable {
        (bool ok, ) = walletLibrary.delegatecall(msg.data);
        require(ok);
    }
}
