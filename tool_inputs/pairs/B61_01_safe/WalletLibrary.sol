// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract WalletLibrary {
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    function initWallet(address owner_) external {
        require(owner == address(0));
        owner = owner_;
    }

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        to.transfer(amount);
    }
}
