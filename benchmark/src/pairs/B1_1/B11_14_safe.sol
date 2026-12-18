// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

contract LendingPool is Ownable, Pausable {
    mapping(address => uint256) public deposits;

    function deposit() external payable whenNotPaused {
        deposits[_msgSender()] += msg.value;
    }

    function borrow(uint256 amount) external whenNotPaused {
        require(amount <= address(this).balance / 10);
        payable(_msgSender()).transfer(amount);
    }

    function pause() external onlyOwner {
        _pause();
    }

    function unpause() external onlyOwner {
        _unpause();
    }
}
