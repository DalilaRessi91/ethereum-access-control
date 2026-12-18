// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract ModularWallet {
    address public owner;
    mapping(address => bool) public approvedModules;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function approveModule(address module) external {
        require(msg.sender == owner);
        approvedModules[module] = true;
    }

    function runModule(address module, bytes calldata data) external {
        require(approvedModules[module]);
        (bool ok, ) = module.delegatecall(data);
        require(ok);
    }

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        to.transfer(amount);
    }
}
