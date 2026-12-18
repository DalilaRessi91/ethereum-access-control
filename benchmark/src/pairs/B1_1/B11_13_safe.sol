// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/Ownable.sol";

contract Presale is Ownable {
    mapping(address => bool) public whitelisted;
    mapping(address => uint256) public allocation;

    function setWhitelist(address account, bool allowed) external {
        require(_msgSender() == owner(), "not owner");
        whitelisted[account] = allowed;
    }

    function buy() external payable {
        require(whitelisted[_msgSender()], "not whitelisted");
        allocation[_msgSender()] += msg.value * 1000;
    }

    function withdraw() external {
        require(_msgSender() == owner(), "not owner");
        payable(owner()).transfer(address(this).balance);
    }
}
