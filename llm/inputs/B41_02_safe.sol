// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/proxy/utils/Initializable.sol";

contract UserVault is Initializable {
    address public owner;

    constructor(address owner_) {
        initialize(owner_);
    }

    function initialize(address owner_) public initializer {
        owner = owner_;
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        to.transfer(amount);
    }
}
