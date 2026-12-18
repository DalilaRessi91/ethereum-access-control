// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract WalletLibrary {
    address public owner;

    function initWallet(address owner_) external {
        require(owner == address(0));
        owner = owner_;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        to.transfer(amount);
    }
}

contract Wallet {
    address public owner;
    address public walletLibrary;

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
