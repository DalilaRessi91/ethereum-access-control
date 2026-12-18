// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/proxy/Clones.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";

contract UserVault is Initializable {
    address public owner;

    constructor() {
        _disableInitializers();
    }

    function initialize(address owner_) external initializer {
        owner = owner_;
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(msg.sender == owner);
        to.transfer(amount);
    }
}

contract VaultFactory {
    address public immutable implementation;

    constructor() {
        implementation = address(new UserVault());
    }

    function createVault() external returns (address vault) {
        vault = Clones.clone(implementation);
        UserVault(payable(vault)).initialize(msg.sender);
    }
}
