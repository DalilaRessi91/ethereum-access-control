// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Vault {
    address public owner;
    address public treasury;

    constructor() payable {
        owner = msg.sender;
        treasury = msg.sender;
    }

    receive() external payable {}

    function setTreasury(address newTreasury) external {
        require(msg.sender == owner);
        _setTreasury(newTreasury);
    }

    function _setTreasury(address newTreasury) internal {
        treasury = newTreasury;
    }

    function collect() external {
        payable(treasury).transfer(address(this).balance);
    }
}
