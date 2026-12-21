// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/access/Ownable.sol";

contract Vault is Ownable {
    constructor() payable {
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external onlyOwner {
        _withdraw(to, amount);
    }

    function _withdraw(address payable to, uint256 amount) internal {
        to.transfer(amount);
    }
}
